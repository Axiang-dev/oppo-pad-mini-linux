#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-only

from collections import deque
from importlib.machinery import SourceFileLoader
from importlib.util import module_from_spec, spec_from_loader
from pathlib import Path
from struct import pack
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import Mock, patch


source = Path(__file__).resolve().parents[1] / "armada/device-config/bluetooth-address-setup"
loader = SourceFileLoader("bluetooth_address_setup", str(source))
helper = module_from_spec(spec_from_loader(loader.name, loader))
loader.exec_module(helper)
ADDRESS = bytes.fromhex("665544332202")
UART = (3, 42)
MOVED = (4, 43)
REPLACED = (3, 44)


class ControllerChannel:
    def __init__(self, exchanges):
        self.exchanges = deque(exchanges)
        self.events = deque()

    def settimeout(self, timeout):
        assert timeout > 0

    def send(self, request):
        expected, events = self.exchanges.popleft()
        assert request == expected
        self.events.extend(events)
        return 0 if events[0][:2] == pack("<H", helper.CMD_STATUS) else len(request)

    def recv(self, size):
        return self.events.popleft()


def reply(index, command, status, data=b"", event=helper.CMD_COMPLETE):
    return pack("<HHHHB", event, index, len(data) + 3, command, status) + data


def command(index, opcode, response, payload=b""):
    return pack("<HHH", opcode, index, len(payload)) + payload, response


class BluetoothAddressTests(unittest.TestCase):
    def test_enumerate_uart_ignoring_usb_and_disappearing_devices(self):
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            uart = root / "898000.serial/bluetooth/hci3"
            usb = root / "usb1/bluetooth/hci1"
            uart.mkdir(parents=True)
            usb.mkdir(parents=True)
            devices = Mock(spec=Path)
            devices.glob.return_value = [uart, usb, root / "hci2"]
            self.assertEqual(helper.onboard_controller(devices), (3, uart.stat().st_ino))
            uart.rmdir()
            self.assertIsNone(helper.onboard_controller(devices))

    def configure(self, controllers, exchanges):
        channel = ControllerChannel(exchanges)
        with patch.object(helper, "onboard_controller", side_effect=controllers):
            with patch.object(helper, "sleep"):
                helper.configure(channel, ADDRESS)
        self.assertFalse(channel.exchanges)

    def test_existing_address_needs_no_write(self):
        self.configure([UART, UART], [
            command(3, helper.READ_INFO, [
                reply(0, helper.READ_INFO, 0, bytes(6)),
                reply(3, helper.READ_CONFIG, 0),
                reply(3, helper.READ_INFO, 0, event=helper.CMD_STATUS),
                reply(3, helper.READ_INFO, 0, ADDRESS),
            ]),
        ])

    def test_verify_after_controller_index_changes(self):
        unavailable = reply(3, helper.READ_INFO, helper.INVALID_INDEX, event=helper.CMD_STATUS)
        self.configure([UART, UART, UART, MOVED, MOVED, MOVED, MOVED], [
            command(3, helper.READ_INFO, [unavailable]),
            command(3, helper.READ_CONFIG, [
                reply(3, helper.READ_CONFIG, 0, pack("<HII", 0, 2, 2)),
            ]),
            command(3, helper.SET_PUBLIC_ADDRESS, [
                reply(3, helper.SET_PUBLIC_ADDRESS, 0, bytes(4)),
            ], ADDRESS),
            command(3, helper.READ_INFO, [unavailable]),
            command(4, helper.READ_INFO, [reply(4, helper.READ_INFO, 0, bytes(6))]),
            command(4, helper.READ_INFO, [reply(4, helper.READ_INFO, 0, ADDRESS)]),
        ])

    def test_keep_existing_different_address(self):
        with self.assertRaisesRegex(ValueError, "already has another address"):
            self.configure([UART, UART], [
                command(3, helper.READ_INFO, [reply(3, helper.READ_INFO, 0, ADDRESS[::-1])]),
            ])

    def test_address_write_requires_only_the_address_to_be_missing(self):
        self.configure([UART, UART, UART], [
            command(3, helper.READ_INFO, [reply(3, helper.READ_INFO, helper.INVALID_INDEX)]),
            command(3, helper.READ_CONFIG, [
                reply(3, helper.READ_CONFIG, 0, pack("<HII", 0, 3, 3)),
            ]),
            command(3, helper.READ_INFO, [reply(3, helper.READ_INFO, 0, ADDRESS)]),
        ])

    def missing_address(self):
        return [
            command(3, helper.READ_INFO, [reply(3, helper.READ_INFO, helper.INVALID_INDEX)]),
            command(3, helper.READ_CONFIG, [reply(3, helper.READ_CONFIG, 0, pack("<HII", 0, 2, 2))]),
        ]

    def test_skip_stale_address_write_after_index_reuse(self):
        self.configure([UART, REPLACED, REPLACED, REPLACED], [
            *self.missing_address(),
            command(3, helper.READ_INFO, [reply(3, helper.READ_INFO, 0, ADDRESS)]),
        ])

    def test_recheck_after_disappearing_at_write(self):
        self.configure([UART, UART, None, MOVED, MOVED], [
            *self.missing_address(),
            command(3, helper.SET_PUBLIC_ADDRESS, [
                reply(3, helper.SET_PUBLIC_ADDRESS, helper.INVALID_INDEX, event=helper.CMD_STATUS),
            ], ADDRESS),
            command(4, helper.READ_INFO, [reply(4, helper.READ_INFO, 0, ADDRESS)]),
        ])

    def test_once_per_instance_when_replacement_needs_an_address(self):
        write = command(3, helper.SET_PUBLIC_ADDRESS, [reply(3, helper.SET_PUBLIC_ADDRESS, 0, bytes(4))], ADDRESS)
        self.configure([UART, UART, UART, REPLACED, REPLACED, REPLACED, REPLACED], [
            *self.missing_address(), write,
            command(3, helper.READ_INFO, [reply(3, helper.READ_INFO, helper.INVALID_INDEX)]),
            *self.missing_address(), write,
            command(3, helper.READ_INFO, [reply(3, helper.READ_INFO, 0, ADDRESS)]),
        ])

    def test_discard_stale_success_and_preserve_other_address(self):
        with self.assertRaisesRegex(ValueError, "already has another address"):
            self.configure([UART, REPLACED, REPLACED, REPLACED], [
                command(3, helper.READ_INFO, [reply(3, helper.READ_INFO, 0, ADDRESS)]),
                command(3, helper.READ_INFO, [reply(3, helper.READ_INFO, 0, ADDRESS[::-1])]),
            ])

    def test_rfkill_error_never_unblocks_or_retries(self):
        with self.assertRaisesRegex(ValueError, "Could not configure"):
            self.configure([UART, UART], [
                *self.missing_address(),
                command(3, helper.SET_PUBLIC_ADDRESS, [
                    reply(3, helper.SET_PUBLIC_ADDRESS, 0x12, event=helper.CMD_STATUS),
                ], ADDRESS),
            ])


if __name__ == "__main__":
    unittest.main()
