#!/usr/bin/env python3
"""Host regression for bounded stream requests through the actual patched parser."""
import pathlib
import runpy
from pymavlink.dialects.v20 import ardupilotmega as m
ctx=runpy.run_path(str(pathlib.Path(__file__).with_name("test_renova_rc7_full.py")),run_name="__main__")
lib,feed,wire=ctx["lib"],ctx["feed"],ctx["wire"]
count=0
def request(stream,rate,start):
    return m.MAVLink_request_data_stream_message(1,1,stream,rate,start)
for seq in range(256):
    for stream in (0,1,2,3,4,6,10,11,12):
        for rate,start in ((1,1),(5,1),(10,1),(0,0)):
            frame=wire(request(stream,rate,start),seq)
            assert feed(0,frame)==[66],(stream,rate,start,seq)
            assert lib.length()==6
            assert bytes(lib.field(i) for i in range(6))==frame[10:-2].ljust(6,b"\0")
            assert feed(0,frame[:-1]+bytes([frame[-1]^1]))==[]
            count+=2
    for stream,rate,start in ((5,2,1),(255,2,1),(10,11,1),(10,65535,1),(10,5,2)):
        assert feed(0,wire(request(stream,rate,start),seq))==[]
        count+=1
    assert feed(0,wire(request(10,5,1),seq,True))==[66]
    count+=1
print(f"RC8: {count} bounded telemetry request checks passed (wire parser only).")
