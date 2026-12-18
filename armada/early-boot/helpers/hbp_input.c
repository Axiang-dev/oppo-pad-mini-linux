// SPDX-License-Identifier: GPL-2.0-or-later
/* Experimental OPD2515 HBP: sensor frames to a Linux type-B touchscreen. */
#define _GNU_SOURCE
#include <errno.h>
#include <fcntl.h>
#include <limits.h>
#include <linux/input.h>
#include <linux/uinput.h>
#include <poll.h>
#include <signal.h>
#include <stdbool.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/ioctl.h>
#include <sys/syscall.h>
#include <unistd.h>

#define ROWS 32
#define COLS 48
#define CELLS (ROWS * COLS)
#define FRAME_SIZE 3726
#define MATRIX_OFFSET 20
#define BASE_FRAMES 9
#define MIN_LEVEL 65
#define MIN_PEAK 115
#define MAX_CONTACT_SPAN 7
#define MAX_POINTS 10
#define MAX_X 1679
#define MAX_Y 2519
#define SUBPIXEL 256
#define MAX_STEP (8 * SUBPIXEL)
#define PRESS_FRAMES 3
#define RELEASE_FRAMES 2
#define DEVICE_NAME "OPD2515 HBP Touchscreen"

struct point {
	int row, col, peak;
};

struct slot {
	struct point point;
	int id, hits, misses;
};

static volatile sig_atomic_t stop_requested;
static volatile sig_atomic_t calibration_enabled;
static int16_t calibration[BASE_FRAMES][CELLS];
static int baseline[CELLS];
static struct slot slots[MAX_POINTS];
static int next_id = 1;
static bool swap_axes;

static void request_stop(int sig)
{
	(void)sig;
	stop_requested = 1;
}

static void enable_calibration(int sig)
{
	(void)sig;
	calibration_enabled = 1;
}

static unsigned le16(const uint8_t *data)
{
	return data[0] | ((unsigned)data[1] << 8);
}

static bool valid_frame(const uint8_t *data)
{
	unsigned sum = 0;

	for (int i = 0; i < 12; i++)
		sum += data[i];
	return data[0] == 0x80 && le16(data + 6) == FRAME_SIZE && sum == le16(data + 12);
}

static int compare_int(const void *a, const void *b)
{
	int x = *(const int *)a, y = *(const int *)b;
	return (x > y) - (x < y);
}

static void initialize_baseline(void)
{
	for (int i = 0; i < CELLS; i++) {
		int values[BASE_FRAMES];

		for (int sample = 0; sample < BASE_FRAMES; sample++)
			values[sample] = calibration[sample][i];
		qsort(values, BASE_FRAMES, sizeof(values[0]), compare_int);
		baseline[i] = values[BASE_FRAMES / 2] * SUBPIXEL;
	}
}

static int strongest_first(const void *a, const void *b)
{
	const struct point *x = a, *y = b;
	return compare_int(&y->peak, &x->peak);
}

static int find_points(const int16_t *sample, struct point *points)
{
	int response[CELLS], queue[CELLS];
	bool active[CELLS];
	struct point candidates[CELLS / 3];
	int found = 0;

	/* Screen updates can shift an entire sensor row. A finger covers a
	 * small fraction of a row, so its signal survives median subtraction.
	 */
	for (int row = 0; row < ROWS; row++) {
		int sorted[COLS];
		for (int col = 0; col < COLS; col++) {
			int i = row * COLS + col;
			sorted[col] = response[i] = baseline[i] / SUBPIXEL - sample[i];
		}
		qsort(sorted, COLS, sizeof(sorted[0]), compare_int);
		int common = (sorted[COLS / 2 - 1] + sorted[COLS / 2]) / 2;
		for (int col = 0; col < COLS; col++) {
			int i = row * COLS + col;
			response[i] -= common;
			active[i] = response[i] >= MIN_LEVEL;
		}
	}

	for (int start = 0; start < CELLS; start++) {
		if (!active[start])
			continue;
		active[start] = false;
		queue[0] = start;
		int end = 1, peak = 0, weight_sum = 0;
		int top = ROWS, bottom = -1, left = COLS, right = -1;
		int64_t row_sum = 0, col_sum = 0;

		for (int head = 0; head < end; head++) {
			int i = queue[head], row = i / COLS, col = i % COLS;
			int neighbors[] = { row ? i - COLS : -1, row < ROWS - 1 ? i + COLS : -1,
					    col ? i - 1 : -1, col < COLS - 1 ? i + 1 : -1 };
			int weight = response[i] - MIN_LEVEL + 1;

			if (row < top) top = row;
			if (row > bottom) bottom = row;
			if (col < left) left = col;
			if (col > right) right = col;

			if (response[i] > peak)
				peak = response[i];
			row_sum += row * weight;
			col_sum += col * weight;
			weight_sum += weight;
			for (size_t n = 0; n < sizeof(neighbors) / sizeof(neighbors[0]); n++) {
				int j = neighbors[n];

				if (j >= 0 && active[j]) {
					active[j] = false;
					queue[end++] = j;
				}
			}
		}
		if (end >= 3 && peak >= MIN_PEAK && bottom > top && right > left &&
		    bottom - top < MAX_CONTACT_SPAN && right - left < MAX_CONTACT_SPAN)
			candidates[found++] = (struct point) { row_sum * SUBPIXEL / weight_sum,
							      col_sum * SUBPIXEL / weight_sum, peak };
	}

	if (!found) {
		for (int i = 0; i < CELLS; i++) {
			int difference = sample[i] * SUBPIXEL - baseline[i];

			if (abs(difference) < MIN_LEVEL * SUBPIXEL)
				baseline[i] += difference / 256;
		}
	}
	qsort(candidates, found, sizeof(candidates[0]), strongest_first);
	if (found > MAX_POINTS)
		found = MAX_POINTS;
	memcpy(points, candidates, found * sizeof(points[0]));
	return found;
}

static void track_points(const struct point *points, int count)
{
	bool matched_slots[MAX_POINTS] = {false};
	bool matched_points[MAX_POINTS] = {false};

	for (;;) {
		int best_slot = -1, best_point = -1;
		int best_distance = MAX_STEP * MAX_STEP;

		for (int slot = 0; slot < MAX_POINTS; slot++) {
			if (!slots[slot].id || matched_slots[slot])
				continue;
			for (int i = 0; i < count; i++) {
				if (matched_points[i])
					continue;
				int dx = points[i].col - slots[slot].point.col;
				int dy = points[i].row - slots[slot].point.row;
				int distance = dx * dx + dy * dy;

				if (distance < best_distance) {
					best_distance = distance;
					best_slot = slot;
					best_point = i;
				}
			}
		}
		if (best_slot < 0)
			break;
		matched_slots[best_slot] = matched_points[best_point] = true;
		slots[best_slot].point = points[best_point];
		slots[best_slot].misses = 0;
		if (slots[best_slot].hits < PRESS_FRAMES)
			slots[best_slot].hits++;
	}

	for (int slot = 0; slot < MAX_POINTS; slot++) {
		if (slots[slot].id && !matched_slots[slot] &&
		    (slots[slot].hits < PRESS_FRAMES || ++slots[slot].misses >= RELEASE_FRAMES))
			slots[slot].id = 0;
	}
	for (int i = 0; i < count; i++) {
		if (matched_points[i])
			continue;
		for (int slot = 0; slot < MAX_POINTS; slot++) {
			if (slots[slot].id)
				continue;
			slots[slot] = (struct slot) { .point = points[i], .id = next_id, .hits = 1 };
			next_id = next_id == INT_MAX ? 1 : next_id + 1;
			break;
		}
	}
}

static int axis(int fd, unsigned code, int maximum)
{
	struct uinput_abs_setup setup = { .code = code, .absinfo.maximum = maximum };

	if (ioctl(fd, UI_SET_ABSBIT, code) < 0)
		return -1;
	return ioctl(fd, UI_ABS_SETUP, &setup);
}

static int create_input(void)
{
	struct uinput_setup setup = { .id = { BUS_VIRTUAL, 0, 0, 1 }, .name = DEVICE_NAME };
	int fd = open("/dev/uinput", O_WRONLY | O_CLOEXEC);

	if (fd < 0)
		return -1;
	if (ioctl(fd, UI_SET_PROPBIT, INPUT_PROP_DIRECT) < 0 ||
	    ioctl(fd, UI_SET_EVBIT, EV_KEY) < 0 || ioctl(fd, UI_SET_KEYBIT, BTN_TOUCH) < 0 ||
	    ioctl(fd, UI_SET_EVBIT, EV_ABS) < 0 || axis(fd, ABS_X, MAX_X) < 0 ||
	    axis(fd, ABS_Y, MAX_Y) < 0 || axis(fd, ABS_MT_SLOT, MAX_POINTS - 1) < 0 ||
	    axis(fd, ABS_MT_TRACKING_ID, INT_MAX) < 0 || axis(fd, ABS_MT_POSITION_X, MAX_X) < 0 ||
	    axis(fd, ABS_MT_POSITION_Y, MAX_Y) < 0 || ioctl(fd, UI_DEV_SETUP, &setup) < 0 ||
	    ioctl(fd, UI_DEV_CREATE) < 0) {
		int saved = errno;

		close(fd);
		errno = saved;
		return -1;
	}
	return fd;
}

static int x_position(struct point point)
{
	return swap_axes ? point.row * MAX_X / ((ROWS - 1) * SUBPIXEL) :
	       point.col * MAX_X / ((COLS - 1) * SUBPIXEL);
}

static int y_position(struct point point)
{
	return swap_axes ? point.col * MAX_Y / ((COLS - 1) * SUBPIXEL) :
	       point.row * MAX_Y / ((ROWS - 1) * SUBPIXEL);
}

static int publish(int fd)
{
	static struct slot previous[MAX_POINTS];
	struct input_event events[5 * MAX_POINTS + 4];
	int count = 0, primary = -1;

	struct slot visible[MAX_POINTS] = {0};
	for (int i = 0; i < MAX_POINTS; i++) {
		if (slots[i].id && slots[i].hits >= PRESS_FRAMES) {
			visible[i] = slots[i];
			if (primary < 0)
				primary = i;
		}
	}
#define EMIT(kind, key, val) (events[count++] = (struct input_event) { .type = (kind), .code = (key), .value = (val) })
	EMIT(EV_KEY, BTN_TOUCH, primary >= 0);
	for (int i = 0; i < MAX_POINTS; i++) {
		if (!visible[i].id && !previous[i].id)
			continue;
		EMIT(EV_ABS, ABS_MT_SLOT, i);
		if (visible[i].id != previous[i].id) {
			if (previous[i].id)
				EMIT(EV_ABS, ABS_MT_TRACKING_ID, -1);
			if (visible[i].id)
				EMIT(EV_ABS, ABS_MT_TRACKING_ID, visible[i].id);
		}
		if (visible[i].id) {
			EMIT(EV_ABS, ABS_MT_POSITION_X, x_position(visible[i].point));
			EMIT(EV_ABS, ABS_MT_POSITION_Y, y_position(visible[i].point));
		}
	}
	if (primary >= 0) {
		EMIT(EV_ABS, ABS_X, x_position(visible[primary].point));
		EMIT(EV_ABS, ABS_Y, y_position(visible[primary].point));
	}
	EMIT(EV_SYN, SYN_REPORT, 0);
#undef EMIT
	ssize_t written = write(fd, events, count * sizeof(events[0]));
	if (written < 0)
		return -1;
	if ((size_t)written != count * sizeof(events[0])) {
		errno = EIO;
		return -1;
	}
	memcpy(previous, visible, sizeof(previous));
	return 0;
}

#include "live_input.h"

static int run(int frames, int output, bool replay, bool measure, struct live_input *live)
{
	uint8_t frame[FRAME_SIZE];
	int usable = 0, sample_index = 0;
	bool published_contact = false;

	while (!stop_requested) {
		if (!replay) {
			struct pollfd ready[] = {
				{ .fd = frames, .events = POLLIN },
				{ .fd = live ? live->weston_fd : -1, .events = POLLIN },
			};
			int wake = poll(ready, 2, 1000);

			if (wake < 0 && errno == EINTR)
				continue;
			if (wake < 0)
				return -1;
			if (ready[1].revents)
				return 0;
			if (!wake) {
				if (published_contact && output >= 0) {
					memset(slots, 0, sizeof(slots));
					if (publish(output) < 0)
						return -1;
					published_contact = false;
				}
				continue;
			}
		}
		ssize_t bytes = read(frames, frame, sizeof(frame));
		if (bytes < 0 && errno == EINTR)
			continue;
		if (bytes == 0 && replay)
			return 0;
		if (bytes < 0)
			return -1;
		if (bytes != sizeof(frame) || !valid_frame(frame)) {
			errno = EPROTO;
			return -1;
		}

		int16_t matrix[CELLS];
		for (int i = 0; i < CELLS; i++)
			matrix[i] = (int16_t)le16(frame + MATRIX_OFFSET + 2 * i);
		if (!calibration_enabled)
			continue;
		if (usable < BASE_FRAMES) {
			memcpy(calibration[usable++], matrix, sizeof(matrix));
			if (usable == BASE_FRAMES) {
				initialize_baseline();
				if (live) {
					if (start_existing(live, output) < 0)
						return -1;
					puts("HBP_EXISTING_DEVICE_UPDATED");
				}
				if (!replay) {
					puts(measure ? "HBP_MEASURE_READY" : "HBP_INPUT_READY");
					fflush(stdout);
				}
			}
			continue;
		}

		struct point points[MAX_POINTS];
		int count = find_points(matrix, points);
		track_points(points, count);
		if (replay || measure) {
			if (measure && sample_index++ % 8)
				continue;
			printf("%u", le16(frame + 4));
			for (int i = 0; i < MAX_POINTS; i++)
				if (slots[i].id && slots[i].hits >= PRESS_FRAMES)
					printf(" %d:%d,%d", slots[i].id,
					       measure ? slots[i].point.row / SUBPIXEL : x_position(slots[i].point),
					       measure ? slots[i].point.col / SUBPIXEL : y_position(slots[i].point));
			putchar('\n');
			if (measure)
				fflush(stdout);
		} else {
			bool contact = false;
			for (int i = 0; i < MAX_POINTS; i++)
				contact |= slots[i].id && slots[i].hits >= PRESS_FRAMES;
			if ((contact || published_contact) && publish(output) < 0)
				return -1;
			published_contact = contact;
		}
	}
	return 0;
}

int main(int argc, char **argv)
{
	int option = 1;
	if (argc > option && !strcmp(argv[option], "--swap-xy")) {
		swap_axes = true;
		option++;
	}
	int remaining = argc - option;
	bool replay = remaining == 2 && !strcmp(argv[option], "--replay");
	bool adopt = option == 1 && remaining == 5 && !strcmp(argv[option], "--adopt");
	bool probe_adopt = option == 1 && remaining == 4 && !strcmp(argv[option], "--probe-adopt");
	struct live_input live = { .old_fd = -1, .weston_fd = -1 };
	if (probe_adopt) {
		int fd = open_existing(&live, atoi(argv[2]), atoi(argv[3]), argv[4]);
		if (fd < 0) {
			perror("probe existing uinput device");
			return 1;
		}
		close(fd);
		close(live.old_fd);
		puts("HBP_EXISTING_DEVICE_VERIFIED");
		return 0;
	}
	bool wait_display = remaining == 1 && !strcmp(argv[option], "--wait-display");
	bool measure = remaining == 1 && !strcmp(argv[option], "--measure");
	swap_axes |= adopt;
	if (remaining && !replay && !wait_display && !measure && !adopt) {
		fprintf(stderr, "Usage: %s [--swap-xy] [--replay FILE | --wait-display | --measure]\n"
			"       %s --adopt PID FD WESTON_PID SYSNAME\n"
			"       %s --probe-adopt PID FD SYSNAME\n", argv[0], argv[0], argv[0]);
		return 2;
	}
	int frames = open(replay ? argv[option + 1] : "/dev/goodix-hbp", O_RDONLY | O_CLOEXEC);
	if (frames < 0) {
		perror("open HBP stream");
		return 1;
	}
	int output = -1;
	if (adopt) {
		live.weston_fd = syscall(SYS_pidfd_open, atoi(argv[4]), 0);
		if (live.weston_fd >= 0)
			output = open_existing(&live, atoi(argv[2]), atoi(argv[3]), argv[5]);
	} else if (!replay && !measure) {
		output = create_input();
	}
	if (!replay && !measure && output < 0) {
		perror("create uinput touchscreen");
		close(frames);
		return 1;
	}
	struct sigaction action = { .sa_handler = request_stop };
	sigemptyset(&action.sa_mask);
	sigaction(SIGINT, &action, NULL);
	sigaction(SIGTERM, &action, NULL);
	calibration_enabled = !wait_display;
	action.sa_handler = enable_calibration;
	sigaction(SIGUSR1, &action, NULL);
	if (wait_display) {
		puts("HBP_DEVICE_READY");
		fflush(stdout);
	}
	int result = run(frames, output, replay, measure, adopt ? &live : NULL);
	if (result < 0)
		perror("HBP input");
	if (live.paused) {
		release_existing_slots(output);
		syscall(SYS_pidfd_send_signal, live.old_fd, SIGCONT, NULL, 0);
	}
	if (output >= 0) {
		if (!adopt)
			ioctl(output, UI_DEV_DESTROY);
		close(output);
	}
	close(frames);
	return result < 0;
}
