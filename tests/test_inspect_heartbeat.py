# SPDX-License-Identifier: GPL-3.0-or-later
import struct
import unittest
from tools.inspect_heartbeat import heartbeats, x25


def fixture():
    header = bytes([9, 7, 1, 1, 0])
    payload = struct.pack("<IBBBBB", 0, 2, 3, 0, 3, 3)
    return b"\xfe" + header + payload + struct.pack("<H", x25(header + payload + b"\x32"))


class HeartbeatTests(unittest.TestCase):
    def test_crc_reference(self):
        # MAVLink uses the accumulator before the final X.25 XOR.
        self.assertEqual(x25(b"123456789"), 0x6f91)

    def test_valid_and_noise(self):
        self.assertEqual(list(heartbeats(b"noise" + fixture()))[0]["system_id"], 1)
        self.assertEqual(len(list(heartbeats(fixture() * 2))), 2)

    def test_invalid_and_truncated(self):
        frame = fixture()
        self.assertEqual(list(heartbeats(frame[:-1])), [])
        self.assertEqual(list(heartbeats(frame[:-1] + bytes([frame[-1] ^ 1]))), [])
        self.assertEqual(list(heartbeats(b"")), [])


if __name__ == "__main__":
    unittest.main()
