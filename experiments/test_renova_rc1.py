#!/usr/bin/env python3
"""RC1 consolidated host regression; wire compatibility, not flight validation."""
import pathlib
import re
import runpy
import sys
from pymavlink.dialects.v20 import ardupilotmega as m

root=pathlib.Path(sys.argv[1]).resolve()
out=pathlib.Path(sys.argv[2]).resolve()
here=pathlib.Path(__file__).resolve().parent
# Existing tests exercise the real helper on both channels and parameter replies.
ctx=runpy.run_path(str(here/"test_mavlink2_v03.py"),run_name="__main__")
lib=ctx["lib"]
header=(root/"libraries/GCS_MAVLink/include/mavlink/v1.0/ardupilotmega/ardupilotmega.h").read_text()
def table(name):
    return [int(x) for x in re.search(r"#define "+name+r"\s+\{([^}]+)\}",header).group(1).split(",")]
lengths=table("MAVLINK_MESSAGE_LENGTHS")
crcs=table("MAVLINK_MESSAGE_CRCS")
ids=(0,1,2,22,24,26,27,29,30,33,34,35,36,42,62,65,74,125,150,152,163,165,166,173,178,253)
count=0
for ident in ids:
    n=lengths[ident]
    assert 0<n<=104,ident
    cls=m.mavlink_map[ident]
    assert cls.crc_extra==crcs[ident],(ident,cls.crc_extra,crcs[ident])
    for ch,magic in [(0,253),(1,254)]:
        lib.send_telemetry(ch,ident,n,crcs[ident])
        data=bytes(lib.at(ch,i) for i in range(lib.size(ch)))
        assert data[0]==magic,(ident,ch,data.hex())
        msg=m.MAVLink(None).parse_char(data)
        assert msg is not None and msg.get_msgId()==ident,(ident,ch)
        count+=1
print(f"RC1: {count} additional legacy telemetry wire compatibility checks passed.")
print("Allowlist coverage is not evidence that every message is scheduled by the vehicle.")
