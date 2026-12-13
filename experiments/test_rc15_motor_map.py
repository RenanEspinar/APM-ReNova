#!/usr/bin/env python3
"""Verify all boot map profiles with the actual output accessor and v2 parser."""
import itertools, pathlib, re, subprocess, sys, runpy
from pymavlink.dialects.v20 import ardupilotmega as m
root=pathlib.Path(sys.argv[1]); out=pathlib.Path(sys.argv[2]); out.mkdir(parents=True,exist_ok=True)
radio=(root/"ArduCopter/radio.pde").read_text()
maps=list(map(int,re.search(r"maps\[24\] PROGMEM = \{([0-9,]+)\}",radio).group(1).split(",")))
assert len(maps)==len(set(maps))==24
assert maps[0]==228 and maps[7]==177
assert "static bool map_latched;" in radio
assert radio.index("motors.set_renova_motor_map")<radio.index("motors.set_update_rate")
header=(root/"libraries/AP_Motors/AP_Motors_Class.h").read_text()
method=re.search(r"uint8_t motor_channel\(uint8_t i\) const \{.*?\n    \}",header,re.S).group(0)
src=out/"map.cpp"
src.write_text('#include <stdint.h>\n#include <assert.h>\n#define CONFIG_HAL_BOARD 2\n#define HAL_BOARD_APM2 2\n#define pgm_read_byte(p) (*(p))\nstruct Motor { uint8_t _renova_motor_map; uint8_t _motor_to_channel_map[8];\n'+method+'\n};\nint main(){ Motor m={228,{0,1,2,3,4,5,6,7}};\n'+''.join('m._renova_motor_map='+str(v)+';\n'+''.join('assert(m.motor_channel('+str(i)+')=='+str(p[i] if i<4 else i)+');\n' for i in range(8)) for v,p in zip(maps,itertools.permutations(range(4))))+'}\n')
exe=out/"map_test"
subprocess.run(["c++","-std=c++11","-Wall","-Werror",str(src),"-o",str(exe)],check=True)
subprocess.run([str(exe.resolve())],check=True)
matrix=(root/"libraries/AP_Motors/AP_MotorsMatrix.cpp").read_text()
assert matrix.count("motor_channel(i)")==5
assert "disable_aux_channel(motor_channel(motor_num))" in matrix
assert "motor_channel(i), _rc_throttle.radio_in" in (root/"libraries/AP_Motors/AP_Motors_Class.cpp").read_text()
ctx=runpy.run_path(str(pathlib.Path(__file__).with_name("test_renova_rc13_full.py")),run_name="__main__")
wire,feed=ctx["wire"],ctx["feed"]
for seq in (0,127,255):
    for value in list(range(24))+[-1,24,7.5,float("nan"),float("inf")]:
        msg=m.MAVLink_param_set_message(1,1,b"RN_MOT_MAP",value,m.MAV_PARAM_TYPE_REAL32)
        expected=[23] if value in range(24) else []
        assert feed(0,wire(msg,seq))==expected
print("PASS: 24 unique output permutations, actual accessor, scoped wire writes; physical test pending")
