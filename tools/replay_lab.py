# SPDX-License-Identifier: GPL-3.0-or-later
"""Deterministic offline heartbeat replay; no hardware or network I/O."""
import argparse
import json
import random
import struct
from tools.inspect_heartbeat import heartbeats


def reference_crc(data):
    """Bitwise CRC-16/MCRF4XX, independent of the production parser."""
    crc = 0xffff
    for byte in data:
        crc ^= byte
        for _ in range(8):
            crc = (crc >> 1) ^ (0x8408 if crc & 1 else 0)
    return crc


def frame(sequence):
    header = bytes([9, sequence % 256, 1, 1, 0])
    payload = struct.pack("<IBBBBB", 0, 2, 3, 0, 3, 3)
    crc = reference_crc(header + payload + bytes([50]))
    return bytes([254]) + header + payload + struct.pack("<H", crc)


def run(count=1000, seed=42, drop=0.1, corrupt=0.1):
    if not 1 <= count <= 100000:
        raise ValueError("count must be between 1 and 100000")
    if not 0 <= drop <= 1 or not 0 <= corrupt <= 1 or drop + corrupt > 1:
        raise ValueError("invalid fault probabilities")
    rng = random.Random(seed)
    capture = bytearray()
    expected = []
    dropped = damaged = 0
    for index in range(count):
        event = rng.random()
        if event < drop:
            dropped += 1
            continue
        packet = frame(index)
        capture.extend(b"noise")
        if event < drop + corrupt:
            damaged += 1
            capture.extend(packet[:-1] + bytes([packet[-1] ^ 1]))
        else:
            expected.append((len(capture), index % 256))
            capture.extend(packet)
    observed = [(p["offset"], p["sequence"]) for p in heartbeats(capture)]
    return {"generated": count, "dropped": dropped, "corrupted": damaged,
            "expected_valid": len(expected), "decoded": len(observed),
            "matches_reference": observed == expected, "seed": seed}


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--count", type=int, default=1000)
    p.add_argument("--seed", type=int, default=42)
    p.add_argument("--drop", type=float, default=0.1)
    p.add_argument("--corrupt", type=float, default=0.1)
    args = p.parse_args()
    try:
        result = run(args.count, args.seed, args.drop, args.corrupt)
    except ValueError as exc:
        p.error(str(exc))
    print(json.dumps(result, indent=2))
    return 0 if result["matches_reference"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
