#!/usr/bin/env python3
"""Bench-only MAVLink scheduler-load telemetry capture (no actuator commands).

Requires pymavlink and pyserial. Disconnect Mission Planner and all actuators.
Use the same stream configuration when comparing firmware versions.
The optional stream request changes a telemetry rate for this session.
"""
import argparse
import csv
import math
import os
import statistics
import time
from datetime import datetime, timezone

os.environ.pop("MAVLINK20", None)
os.environ.pop("MAVLINK09", None)
from pymavlink import mavutil


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--port", required=True)
    parser.add_argument("--baud", type=int, default=115200)
    parser.add_argument("--seconds", type=float, default=60)
    parser.add_argument("--out", default="cpu-load.csv")
    parser.add_argument("--request-hz", type=int, default=0,
                        help="Optional extended-status stream request; 0 is passive.")
    args = parser.parse_args()
    if not 1 <= args.seconds <= 3600 or not 0 <= args.request_hz <= 10:
        parser.error("seconds must be 1..3600 and request-hz 0..10")
    link = mavutil.mavlink_connection(args.port, baud=args.baud)
    samples = []
    try:
        hb = link.wait_heartbeat(timeout=45)
        if hb is None:
            raise SystemExit("No heartbeat. Check port, firmware and cable.")
        if hb.base_mode & mavutil.mavlink.MAV_MODE_FLAG_SAFETY_ARMED:
            raise SystemExit("Vehicle armed. Abort bench test.")
        sysid, compid = hb.get_srcSystem(), hb.get_srcComponent()
        if args.request_hz:
            link.mav.request_data_stream_send(
                sysid, compid, mavutil.mavlink.MAV_DATA_STREAM_EXTENDED_STATUS,
                args.request_hz, 1)
        t0 = time.monotonic()
        with open(args.out, "x", newline="", encoding="utf-8") as handle:
            writer = csv.writer(handle)
            writer.writerow(["utc_host", "elapsed_s", "system_id",
                             "component_id", "load_raw_permille", "load_pct"])
            while time.monotonic() - t0 < args.seconds:
                msg = link.recv_match(type=["SYS_STATUS", "HEARTBEAT"],
                                      blocking=True, timeout=0.5)
                if msg is None or msg.get_srcSystem() != sysid or msg.get_srcComponent() != compid:
                    continue
                if msg.get_type() == "HEARTBEAT":
                    if msg.base_mode & mavutil.mavlink.MAV_MODE_FLAG_SAFETY_ARMED:
                        raise SystemExit("Vehicle armed during capture. Aborted.")
                    continue
                t = time.monotonic() - t0
                raw = int(msg.load)
                value = raw / 10.0
                writer.writerow([datetime.now(timezone.utc).isoformat(), f"{t:.6f}",
                                 sysid, compid, raw, value])
                samples.append((t, value))
        if not samples:
            raise SystemExit("No SYS_STATUS samples. Try --request-hz 2 or check streams.")
        values = sorted(v for _, v in samples)
        gaps = [b[0] - a[0] for a, b in zip(samples, samples[1:])]
        print(f"N={len(values)} median={statistics.median(values):.2f}% "
              f"p95={values[math.ceil(.95 * len(values))-1]:.2f}% "
              f"max={max(values):.2f}%")
        if gaps:
            print(f"Host receive gap median={statistics.median(gaps):.3f}s "
                  f"max={max(gaps):.3f}s (not loop jitter)")
            if args.request_hz:
                print(f"Receive intervals >2 nominal stream periods: "
                      f"{sum(g > 2 / args.request_hz for g in gaps)}")
        print(f"Out-of-range load samples: {sum(v < 0 or v > 100 for v in values)}")
        print(f"CSV: {args.out}; scheduler estimate, not direct CPU utilization.")
    finally:
        link.close()


if __name__ == "__main__":
    main()
