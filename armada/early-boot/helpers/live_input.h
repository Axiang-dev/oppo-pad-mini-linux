/* SPDX-License-Identifier: GPL-2.0-or-later */
/* Borrow the active virtual device so its compositor can remain in place. */
struct live_input {
	int old_pid, old_fd, weston_fd;
	bool paused;
};

static int open_existing(struct live_input *live, int pid, int fd, const char *expected)
{
	live->old_pid = pid;
	live->old_fd = syscall(SYS_pidfd_open, pid, 0);
	if (live->old_fd < 0)
		return -1;
	int output = syscall(SYS_pidfd_getfd, live->old_fd, fd, 0);
	if (output < 0)
		return -1;
	char name[48] = {0};
	if (ioctl(output, UI_GET_SYSNAME(sizeof(name)), name) < 0 || strcmp(name, expected)) {
		close(output);
		errno = ENODEV;
		return -1;
	}
	return output;
}

static int release_existing_slots(int output)
{
	struct input_event events[2 * MAX_POINTS + 2];
	int count = 0;
	for (int i = 0; i < MAX_POINTS; i++) {
		events[count++] = (struct input_event) { .type = EV_ABS, .code = ABS_MT_SLOT, .value = i };
		events[count++] = (struct input_event) { .type = EV_ABS, .code = ABS_MT_TRACKING_ID, .value = -1 };
	}
	events[count++] = (struct input_event) { .type = EV_KEY, .code = BTN_TOUCH, .value = 0 };
	events[count++] = (struct input_event) { .type = EV_SYN, .code = SYN_REPORT };
	ssize_t written = write(output, events, sizeof(events));
	if (written < 0)
		return -1;
	if ((size_t)written != sizeof(events)) {
		errno = EIO;
		return -1;
	}
	return 0;
}

static int start_existing(struct live_input *live, int output)
{
	if (syscall(SYS_pidfd_send_signal, live->old_fd, SIGSTOP, NULL, 0))
		return -1;
	live->paused = true;
	char path[64];
	snprintf(path, sizeof(path), "/proc/%d/status", live->old_pid);
	for (int attempt = 0; attempt < 50; attempt++) {
		FILE *file = fopen(path, "r");
		if (!file)
			return -1;
		char line[128];
		bool stopping = false;
		while (fgets(line, sizeof(line), file)) {
			if (!strncmp(line, "State:\tT", 8)) {
				stopping = true;
				break;
			}
		}
		fclose(file);
		if (stopping)
			return release_existing_slots(output);
		usleep(2000);
	}
	errno = ETIMEDOUT;
	return -1;
}
