#!/usr/bin/env python3
"""RC3 host regression for scoped writes through actual patched MAVLink helpers."""
import pathlib
import runpy
import sys
from pymavlink.dialects.v20 import ardupilotmega as m
here=pathlib.Path(__file__).resolve().parent
ctx=runpy.run_path(str(here/"test_mavlink2_v03.py"),run_name="__main__")
lib=ctx["lib"]
feed=ctx["feed"]
wire=ctx["wire"]
def req(key,value):
    return m.MAVLink_param_set_message(1,1,key.encode(),value,m.MAV_PARAM_TYPE_REAL32)
count=0
good=[("BATT_VOLT_PIN",13),("BATT_CURR_PIN",12),("BATT_VOLT_MULT",10.1),
      ("BATT_AMP_PERVOLT",17),("BATT_AMP_OFFSET",0),("BATT_CAPACITY",1500)]
bad=[("ARMING_CHECK",1),("FS_BATT_ENABLE",1),("BATT_VOLT_PIN",1),
     ("BATT_CURR_PIN",2),("BATT_VOLT_MULT",float("nan")),
     ("BATT_AMP_PERVOLT",float("inf")),("BATT_CAPACITY",0),
     ("BATT_AMP_OFFSET",-1),("BATT_VOLT_PIN_X",13)]
for seq in range(256):
    for key,value in good:
        frame=wire(req(key,value),seq)
        assert feed(0,frame)==[23],(key,seq)
        assert lib.length()==23
        assert bytes(lib.field(i) for i in range(23))==frame[10:-2].ljust(23,b"\0")
        assert feed(0,frame[:-1]+bytes([frame[-1]^1]))==[]
        count+=2
    for key,value in bad:
        assert feed(0,wire(req(key,value),seq))==[],(key,seq)
        count+=1
    # Existing v1 write path remains parse-compatible; actual storage is not simulated.
    assert feed(0,wire(req("BATT_VOLT_PIN",13),seq,True))==[23]
    count+=1
print(f"RC3: {count} scoped battery write parser checks passed; no hardware or EEPROM validation.")
