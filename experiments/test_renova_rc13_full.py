#!/usr/bin/env python3
"""Test RC13 wire configuration and fixed-channel contract; no flight validation."""
import json
import pathlib
import runpy
import sys
from pymavlink.dialects.v20 import ardupilotmega as m

here=pathlib.Path(__file__).resolve().parent
ctx=runpy.run_path(str(here/"test_renova_rc11_full.py"),run_name="__main__")
lib,feed,wire=ctx["lib"],ctx["feed"],ctx["wire"]
root=pathlib.Path(sys.argv[1]); out=pathlib.Path(sys.argv[2])
good_modes=(0,1,2,3,4,5,6,7,9,11,13,16)
bad_modes=(-1,8,10,12,14,15,17,255,2.5,float("nan"),float("inf"))
def setting(name,value):
    return m.MAVLink_param_set_message(1,1,name.encode(),value,m.MAV_PARAM_TYPE_REAL32)
count=0
for seq in range(256):
    for slot in range(1,7):
        for value in good_modes:
            frame=wire(setting(f"FLTMODE{slot}",value),seq)
            assert feed(0,frame)==[23]
            assert lib.length()==23
            assert bytes(lib.field(i) for i in range(23))==frame[10:-2].ljust(23,b"\0")
            assert feed(0,frame[:-1]+bytes([frame[-1]^1]))==[]
            count+=2
        for value in bad_modes:
            assert feed(0,wire(setting(f"FLTMODE{slot}",value),seq))==[]
            count+=1
    for name in ("SIMPLE","SUPER_SIMPLE"):
        for value in (0,1,31,63):
            assert feed(0,wire(setting(name,value),seq))==[23]
            count+=1
        for value in (-1,64,1.5,float("nan"),float("inf")):
            assert feed(0,wire(setting(name,value),seq))==[]
            count+=1
    for name in ("FLTMODE_CH","FLTMODE0","FLTMODE7","FLTMODE1_X","ARMING_CHECK"):
        for value in (0,5,6,16):
            assert feed(0,wire(setting(name,value),seq))==[]
            count+=1
    # Fixed channel is readable via normal PARAM_REQUEST_READ.
    req=m.MAVLink_param_request_read_message(1,1,b"FLTMODE_CH",-1)
    assert feed(0,wire(req,seq))==[20]
    count+=1
p=(root/"ArduCopter/Parameters.pde").read_text()
assert 'GSCALAR(renova_fltmode_ch, "FLTMODE_CH", 5)' in p
assert 'g.renova_fltmode_ch.set(5);' in p
gcs=(root/"ArduCopter/GCS_Mavlink.pde").read_text()
assert "if (motors.armed()) break;\n        handle_param_set(msg, &DataFlash);" in gcs
common=(root/"libraries/GCS_MAVLink/GCS_Common.cpp").read_text()
assert 'if (strcmp_P(key, PSTR("FLTMODE_CH")) == 0) return;' in common
assert 'g.rc_5.radio_in' in (root/"ArduCopter/switches.pde").read_text()
report={"rc13_wire_checks":count,"scope":"actual host parser; descriptor source assertions; no physical EEPROM or Mission Planner runtime tests"}
(out/"rc13-mode-compatibility.json").write_text(json.dumps(report,indent=2)+"\n")
print(json.dumps(report,indent=2))
