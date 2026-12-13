#!/usr/bin/env python3
"""Decode the actual patched legacy BATTERY_STATUS sender with modern pymavlink."""
import ctypes as C
import pathlib as P
import runpy
import subprocess
import sys
from pymavlink.dialects.v20 import ardupilotmega as m
ctx=runpy.run_path(str(P.Path(__file__).with_name("test_mavlink2_v03.py")),run_name="__main__")
src=ctx["src"]
inc=ctx["inc"]
out=ctx["out"]
src.write_text(src.read_text()+r'''
extern "C" void send_battery(uint16_t mv,int16_t ca,int32_t mah,int8_t remaining) {
    room=255; tx[0].clear();
    uint16_t volts[10];
    for (int i=0;i<10;i++) volts[i]=65535;
    volts[0]=mv;
    mavlink_msg_battery_status_send(MAVLINK_COMM_0,0,0,0,32767,volts,ca,mah,-1,remaining);
}
''')
so=out/"battery.so"
subprocess.run(["c++","-std=gnu++11","-O2","-fPIC","-shared","-I",str(inc),str(src),"-o",str(so)],check=True)
lib=C.CDLL(str(so))
lib.send_battery.argtypes=[C.c_uint16,C.c_int16,C.c_int32,C.c_int8]
lib.at.argtypes=[C.c_uint8,C.c_uint16];lib.at.restype=C.c_uint8
lib.size.argtypes=[C.c_uint8];lib.size.restype=C.c_int
count=0
for mv in (1,12000,15522,16800,65534,65535):
    for ca in (-1,0,1234):
        for mah,remaining in ((-1,-1),(0,100),(123,99),(1500,0)):
            lib.send_battery(mv,ca,mah,remaining)
            data=bytes(lib.at(0,i) for i in range(lib.size(0)))
            assert data[0]==253
            rx=m.MAVLink(None).parse_char(data)
            assert rx is not None and rx.get_type()=="BATTERY_STATUS"
            assert rx.id==0 and rx.voltages==[mv]+[65535]*9
            assert rx.current_battery==ca and rx.current_consumed==mah
            assert rx.temperature==32767 and rx.energy_consumed==-1
            assert rx.battery_remaining==remaining
            count+=1
print(f"RC5: {count} modern battery telemetry decoder checks passed; mocked UART, not hardware.")
