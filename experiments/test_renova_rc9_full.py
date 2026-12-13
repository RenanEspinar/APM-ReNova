#!/usr/bin/env python3
"""RC9 regression for monitor enable through the actual patched parser."""
import pathlib
import runpy
from pymavlink.dialects.v20 import ardupilotmega as m
ctx=runpy.run_path(str(pathlib.Path(__file__).with_name("test_renova_rc8_full.py")),run_name="__main__")
lib,feed,wire=ctx["lib"],ctx["feed"],ctx["wire"]
count=0
def request(key,value):
    return m.MAVLink_param_set_message(1,1,key.encode(),value,m.MAV_PARAM_TYPE_INT8)
for seq in range(256):
    for value in (3,4):
        msg=request("BATT_MONITOR",value)
        frame=wire(msg,seq)
        assert feed(0,frame)==[23]
        assert lib.length()==23
        assert bytes(lib.field(i) for i in range(23))==frame[10:-2].ljust(23,b"\0")
        assert feed(0,frame[:-1]+bytes([frame[-1]^1]))==[]
        assert feed(0,wire(msg,seq,True))==[23]
        count+=3
    for key,value in [("BATT_MONITOR",0),("BATT_MONITOR",1),("BATT_MONITOR",2),("BATT_MONITOR",5),("BATT_MONITOR",3.5),("BATT_MONITOR",float("nan")),("BATT_MONITOR",float("inf")),("BATT_MONITOR_X",4)]:
        assert feed(0,wire(request(key,value),seq))==[]
        count+=1
print(f"RC9: {count} battery monitor parser checks passed; no physical ADC, persistence or reconnect validation.")
