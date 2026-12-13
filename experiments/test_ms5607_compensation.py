#!/usr/bin/env python3
"""Compare the actual patched AVR float arithmetic with an independent reference."""
import ctypes as C
import json
import pathlib as P
import subprocess
import sys

root=P.Path(sys.argv[1])
out=P.Path(sys.argv[2])
out.mkdir(parents=True,exist_ok=True)
s=(root/"libraries/AP_Baro/AP_Baro_MS5611.cpp").read_text()
body=s[s.index("void AP_Baro_MS5611::_calculate()\n{"):s.index("\nfloat AP_Baro_MS5611::get_pressure()")]
src=out/"baro.cpp"
src.write_text("#include <stdint.h>\n#define CONFIG_HAL_BOARD 2\n#define HAL_BOARD_APM2 2\nstruct AP_Baro_MS5611 { uint16_t C1,C2,C3,C4,C5,C6; float D1,D2,Press,Temp; void _calculate(); };\n"+body+"""
extern "C" void calculate(const uint16_t *c, float d1, float d2, float *out) {
    AP_Baro_MS5611 b={c[0],c[1],c[2],c[3],c[4],c[5],d1,d2,0,0};
    b._calculate(); out[0]=b.Press; out[1]=b.Temp;
}
""")
so=out/"baro.so"
subprocess.run(["c++","-std=c++11","-O2","-shared","-fPIC",str(src),"-o",str(so)],check=True)
lib=C.CDLL(str(so))
lib.calculate.argtypes=[C.POINTER(C.c_uint16),C.c_float,C.c_float,C.POINTER(C.c_float)]
lib.calculate.restype=None
c=(46372,43981,29059,27842,31553,28165)
def actual(d1,d2):
    a=(C.c_float*2)()
    lib.calculate((C.c_uint16*6)(*c),d1,d2,a)
    return tuple(a)
def reference(d1,d2):
    # Datasheet equations using double and absolute centidegree temperature.
    dt=d2-c[4]*2**8
    t=2000+dt*c[5]/2**23
    off=c[1]*2**17+c[3]*0 # pressure offset computed below
    off=c[1]*2**17+c[3]*dt/2**6
    sens=c[0]*2**16+c[2]*dt/2**7
    if t<2000:
        off-=61*(t-2000)**2/16
        sens-=2*(t-2000)**2
        if t<-1500:
            off-=15*(t+1500)**2
            sens-=8*(t+1500)**2
        t-=dt**2/2**31
    return (d1*sens/2**21-off)/2**15,t/100
p,t=actual(6465444,8077636)
assert abs(p-110002)<2,(p,t)
assert abs(t-20.00)<0.02,(p,t)
cases=0
max_p=max_t=0
for nominal_temp in (-40,-30,-15.01,-15,-14.99,0,19.99,20,20.01,31.41,60,85):
    d2=round(c[4]*256+(nominal_temp*100-2000)*2**23/c[5])
    for d1 in range(4000000,7000001,10000):
        pa,ta=actual(d1,d2)
        pr,tr=reference(d1,d2)
        max_p=max(max_p,abs(pa-pr))
        max_t=max(max_t,abs(ta-tr))
        assert abs(pa-pr)<0.2 and abs(ta-tr)<0.0001,(d1,d2,pa,pr,ta,tr)
        cases+=1
report=dict(datasheet_example_pressure_pa=p,datasheet_example_temperature_c=t,synthetic_cases=cases,max_float_error_pa=max_p,max_float_error_c=max_t,scope="host float arithmetic only; no sensor, timing, or flight validation")
(out/"baro-test.json").write_text(json.dumps(report,indent=2)+"\n")
print(json.dumps(report,indent=2))
