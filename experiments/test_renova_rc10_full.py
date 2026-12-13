#!/usr/bin/env python3
"""RC10 regression: wire parser permits only level command, not other commands."""
import pathlib
import runpy
import sys
from pymavlink.dialects.v20 import ardupilotmega as m
ctx=runpy.run_path(str(pathlib.Path(__file__).with_name("test_renova_rc9_full.py")),run_name="__main__")
lib,feed,wire=ctx["lib"],ctx["feed"],ctx["wire"]
count=0
def cmd(command=241,params=(0,0,0,0,2,0,0),confirmation=0):
    return m.MAVLink_command_long_message(1,1,command,confirmation,*params)
for seq in range(256):
    for confirmation in (0,1,255):
        frame=wire(cmd(confirmation=confirmation),seq)
        assert feed(0,frame)==[76]
        assert lib.length()==33
        assert bytes(lib.field(i) for i in range(33))==frame[10:-2].ljust(33,b"\0")
        assert feed(0,frame[:-1]+bytes([frame[-1]^1]))==[]
        count+=2
    for command,params in [(241,(0,0,0,0,1,0,0)),(241,(1,0,0,0,2,0,0)),
        (241,(0,0,0,0,2,1,0)),(241,(0,0,0,0,float("nan"),0,0)),
        (241,(0,0,0,0,2,0,float("inf"))),(400,(1,0,0,0,0,0,0)),
        (246,(1,0,0,0,0,0,0)),(183,(1,1500,0,0,0,0,0))]:
        assert feed(0,wire(cmd(command,params),seq))==[]
        count+=1
    assert feed(0,wire(cmd(),seq,True))==[76]
    count+=1
root=pathlib.Path(sys.argv[1])
gcs=(root/"ArduCopter/GCS_Mavlink.pde").read_text()
assert "if (motors.armed() || in_mavlink_delay || !ap.initialised)" in gcs
assert "ahrs.set_trim(Vector3f(r,p,0));" in gcs
assert "mavlink_msg_command_ack_send_buf(msg, chan, packet.command, result);" in gcs
print(f"RC10: {count} scoped level command parser checks passed. No physical IMU/trim or six-position calibration validation.")
