#!/usr/bin/env python3
"""Consolidated read-only bench candidate; no new MAVLink2 control handlers."""
import pathlib
import re
import subprocess
import sys

here=pathlib.Path(__file__).resolve().parent
root=pathlib.Path(sys.argv[1])
subprocess.run([sys.executable,str(here/"integrate_mavlink2_v03.py"),str(root)],check=True)
base=root/"libraries/GCS_MAVLink/include/mavlink/v1.0"
p=base/"mavlink_helpers.h"
s=p.read_text()
# Legacy telemetry message IDs, not command/mission/parameter-write handlers.
ids=(0,1,2,22,24,26,27,29,30,33,34,35,36,42,62,65,74,125,150,152,163,165,166,173,178,253)
old="(msgid == 0 || msgid == 1 || msgid == 2 || msgid == 22 || msgid == 24 || msgid == 30 || msgid == 33 || msgid == 74 || msgid == 152)"
assert s.count(old)==1
s=s.replace(old,"("+" || ".join("msgid == "+str(i) for i in ids)+")")
p.write_text(s)
# Explicit firmware identity in the existing startup text.
p=root/"ArduCopter/ArduCopter.pde"
s=p.read_text()
old='#define THISFIRMWARE "ArduCopter V3.2.1"'
assert s.count(old)==1
s=s.replace(old,'#define THISFIRMWARE "ArduCopter V3.2.1 ReNova RC1"')
p.write_text(s)
print(f"RC1 bench candidate: {len(ids)} TX IDs, unchanged read-only MAVLink2 RX; legacy receive paths retained.")
