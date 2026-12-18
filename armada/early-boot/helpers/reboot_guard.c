// SPDX-License-Identifier: GPL-2.0-or-later
#include <errno.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/reboot.h>
#include <time.h>

int main(int argc, char **argv)
{
	if (argc == 2 && !strcmp(argv[1], "--check")) {
		puts("REBOOT_GUARD_AVAILABLE");
		return 0;
	}
	if (argc != 2)
		return 2;
	char *end;
	long seconds = strtol(argv[1], &end, 10);
	if (*end || seconds < 30 || seconds > 180)
		return 2;
	struct timespec remaining = { .tv_sec = seconds };
	while (nanosleep(&remaining, &remaining)) {
		if (errno != EINTR) {
			perror("reboot timer");
			return 1;
		}
	}
	if (reboot(RB_AUTOBOOT)) {
		perror("reboot diagnostic system");
		return 1;
	}
	return 0;
}
