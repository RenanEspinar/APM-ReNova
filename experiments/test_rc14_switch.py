#!/usr/bin/env python3
"""Exercise actual RC14 switch state machine on host, including reconnect and timer wrap."""
import pathlib, subprocess, sys
root=pathlib.Path(sys.argv[1]); out=pathlib.Path(sys.argv[2])
out.mkdir(parents=True,exist_ok=True)
src=out/"switch_test.cpp"
src.write_text(r'''
#include "renova_ch7.h"
#include <assert.h>
#include <stdint.h>
static void hold(RenovaCh7 &s, uint32_t start, uint32_t end, uint16_t pwm, bool armed) {
    for (uint32_t t=start;t<end;t+=100) assert(s.update(t,pwm,true,armed)==R7_NONE);
}
int main() {
    RenovaCh7 s;
    hold(s,0,4000,1516,false); // boot in arm position is not an arm command
    hold(s,4000,4400,1006,false);
    assert(s.update(4400,1516,true,false)==R7_NONE);
    hold(s,4500,5400,1516,false);
    assert(s.update(5400,1516,true,false)==R7_ARM);
    hold(s,5500,6000,1516,true);
    hold(s,6000,6500,1000,true);
    assert(s.update(6500,1906,false,true)==R7_NONE);
    assert(s.update(6510,1906,true,true)==R7_DISARM);
    assert(s.update(6520,1906,true,false)==R7_NONE);
    assert(s.update(6530,1906,true,true,1200,1400,1600,1950)==R7_NONE);
    assert(s.update(6800,1006,false,false)==R7_NONE);
    hold(s,6900,11000,1516,false); // reconnect in arm position
    assert(s.update(11000,1006,true,false)==R7_NONE);
    assert(s.update(11100,1516,true,false)==R7_NONE); // transient low not enough
    hold(s,11200,13000,1516,false);
    assert(s.update(13000,1516,false,false)==R7_NONE);
    hold(s,13100,16000,1006,false);
    hold(s,16000,16500,1516,false);
    assert(s.update(16500,1516,false,false)==R7_NONE);
    hold(s,16600,21000,1516,false);
    RenovaCh7 custom;
    for(unsigned t=0;t<2500;t+=10) assert(custom.update(t,1000,true,false)==R7_NONE);
    for(unsigned t=2500;t<3000;t+=10) assert(custom.update(t,1500,true,false,1200,1400,1600,1800,500)==R7_NONE);
    assert(custom.update(3000,1500,true,false,1200,1400,1600,1800,500)==R7_ARM);
    for(unsigned p=900;p<=2100;p++) {
        RenovaCh7 trial;
        assert((trial.update(0,p,true,true)==R7_DISARM)==(p>=1800));
    }
    RenovaCh7 wrap;
    assert(wrap.update(UINT32_MAX-1000,1006,true,false)==R7_NONE);
    assert(wrap.update(1000,1006,true,false)==R7_NONE);
    assert(wrap.update(1300,1006,true,false)==R7_NONE);
    assert(wrap.update(1400,1516,true,false)==R7_NONE);
    assert(wrap.update(2400,1516,true,false)==R7_ARM);
    assert(RenovaCh7::position(1201)==0 && RenovaCh7::position(1700)==0);
}
''')
exe=out/"switch_test"
subprocess.run(["c++","-std=c++11","-Wall","-Wextra","-Werror","-I",str(root/"ArduCopter"),str(src),"-o",str(exe)],check=True)
subprocess.run([str(exe.resolve())],check=True)
print("PASS: switch transition tests; not an RF, arming integration or flight test")
