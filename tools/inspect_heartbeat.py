# SPDX-License-Identifier: GPL-3.0-or-later
"""Offline MAVLink 1 HEARTBEAT diagnostic for raw serial captures."""
import argparse
import json
import struct
from pathlib import Path


def x25(data):
    crc = 0xffff
    for byte in data:
        tmp = (byte ^ (crc & 0xff)) & 0xff
        tmp ^= (tmp << 4) & 0xff
        crc = ((crc >> 8) ^ (tmp << 8) ^ (tmp << 3) ^ (tmp >> 4)) & 0xffff
    return crc


def heartbeats(data):
    """Return CRC-validated MAVLink 1 HEARTBEAT frames; never send commands."""
    offset = 0
    while offset + 8 <= len(data):
        if data[offset] != 0xfe:
            offset += 1
            continue
        length = data[offset + 1]
        end = offset + 8 + length
        if length != 9 or data[offset + 5] != 0 or end > len(data):
            offset += 1
            continue
        expected = int.from_bytes(data[end - 2:end], "little")
        if x25(data[offset + 1:end - 2] + bytes([50])) != expected:
            offset += 1
            continue
        custom, vehicle, autopilot, mode, state, version = struct.unpack(
            "<IBBBBB", data[offset + 6:end - 2])
        yield dict(offset=offset, sequence=data[offset + 2],
                   system_id=data[offset + 3], component_id=data[offset + 4],
                   custom_mode=custom, vehicle_type=vehicle, autopilot=autopilot,
                   base_mode=mode, system_status=state, mavlink_version=version)
        offset = end


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("capture", type=Path, help="Raw binary serial capture, not a tlog")
    args = parser.parse_args()
    frames = list(heartbeats(args.capture.read_bytes()))
    print(json.dumps({"valid_v1_heartbeats": len(frames), "frames": frames}, indent=2))
    return 0 if frames else 1


if __name__ == "__main__":
    raise SystemExit(main())
