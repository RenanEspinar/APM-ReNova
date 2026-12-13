#!/usr/bin/env python3
"""Actual integrated parser vs independently generated pymavlink wire fixtures."""
import json
import os
import pathlib
import runpy
import subprocess
import sys
from pymavlink.dialects.v20 import ardupilotmega as m

here = pathlib.Path(__file__).resolve().parent
ctx = runpy.run_path(str(here / "test_renova_rc9_full.py"), run_name="__main__")
lib, feed, wire = (ctx[k] for k in ("lib", "feed", "wire"))
out = pathlib.Path(sys.argv[2])
count = 0

def command(code=241, params=(0,0,0,0,2,0,0), target=1, component=1):
    return m.MAVLink_command_long_message(target, component, code, 0, *params)

def setting(key, value):
    return m.MAVLink_param_set_message(1,1,key.encode(),value,m.MAV_PARAM_TYPE_REAL32)

good = [command(params=p) for p in [(1,0,0,0,0,0,0),(0,0,1,0,0,0,0),
    (0,0,0,1,0,0,0),(0,0,0,0,1,0,0),(0,0,0,0,2,0,0)]]
good += [command(42429,(i,0,0,0,0,0,0),0,0) for i in range(1,7)]
good += [command(242,(i,-4000,0,4000,0,0,0)) for i in (2,5)]
good += [m.MAVLink_heartbeat_message(6,8,0,0,4,3)]
good += [setting(f"RC{ch}_{key}",v) for ch in range(1,9)
         for key,values in [("MIN",[800,1100]),("MAX",[1900,2200]),("TRIM",[1500]),
                            ("REV",[-1,1]),("DZ",[0,200])] for v in values]
good += [setting(k,v) for k,v in [("RENOVA_USB_V2",0),("RENOVA_USB_V2",1),("COMPASS_LEARN",0),("COMPASS_LEARN",1),
    ("COMPASS_USE",1),("COMPASS_AUTODEC",1),("COMPASS_EXTERNAL",1),
    ("COMPASS_DEC",-3.14),("COMPASS_DEC",3.14),("COMPASS_ORIENT",25),
    ("AHRS_ORIENTATION",0),("COMPASS_OFS_X",-4000),("COMPASS_OFS_Y",0),("COMPASS_OFS_Z",4000)]]
bad = [command(c,(1,0,0,0,0,0,0)) for c in (400,246,183,176,300,42424)]
bad += [command(params=p) for p in [(0,0,0,0,0,0,0),(0,0,0,0,4,0,0),
    (1,0,0,0,2,0,0),(0,1,0,0,0,0,0),(0,0,0,0,0,1,0),(0,0,0,0,2,0,1)]]
bad += [command(42429,(p,0,0,0,0,0,0)) for p in (0,7,1.5,float("nan"),float("inf"))]
bad += [command(242,p) for p in [(2,4001,0,0,0,0,0),(1,0,0,0,0,0,0),(2,0,0,0,1,0,0)]]
bad += [setting(k,v) for k,v in [("RENOVA_USB_V2",2),("RENOVA_USB_V2",0.5),("RC0_MIN",1000),("RC9_MIN",1000),("RC1_MIN",799),
    ("RC1_MAX",2201),("RC1_TRIM",1500.5),("RC1_DZ",201),("RC1_REV",0),
    ("RC1_MIN_X",1000),("RC1_FUNCTION",1),("COMPASS_USE",0),("COMPASS_LEARN",2),
    ("COMPASS_ORIENT",26),("AHRS_ORIENTATION",1.5),("COMPASS_DEC",4),
    ("COMPASS_OFS_X",4001),("COMPASS_OFS_X_X",1),("ARMING_CHECK",0),("FS_GCS_ENABLE",0)]]
for value in (float("nan"),float("inf"),float("-inf")):
    bad += [setting(k,value) for k in ("RC1_MIN","RC1_DZ","COMPASS_ORIENT","COMPASS_OFS_X")]
    for i in range(7):
        p=[0,0,0,0,2,0,0];p[i]=value;bad.append(command(params=p))

for seq in range(256):
    for msg in good:
        frame=wire(msg,seq)
        assert feed(0,frame)==[msg.id], (seq,msg)
        expected={0:9,23:23,76:33}[msg.id]
        assert lib.length()==expected
        assert bytes(lib.field(i) for i in range(expected))==frame[10:-2].ljust(expected,b"\0")
        assert feed(0,frame[:-1]+bytes([frame[-1]^1]))==[]
        count+=2
    for msg in bad:
        assert feed(0,wire(msg,seq))==[], (seq,msg)
        count+=1
    # RC10 level path still works on both legacy links.
    for chan in (0,1):
        assert feed(chan,wire(command(),seq,True))==[76]
        count+=1

# Authenticated frames cannot be treated as unsigned, including valid signatures.
for msg in good:
    sender=m.MAVLink(None,srcSystem=255,srcComponent=190)
    sender.signing.secret_key=bytes(range(32));sender.signing.sign_outgoing=True
    assert feed(0,msg.pack(sender))==[]
    assert feed(0,wire(command(),0))==[76]
    count+=2

# Legacy profile does not promote the GCS to a partial v2 command transport.
for enabled in (0,1,0,1):
    lib.set_usb_v2(enabled)
    for channel in (0,1):
        lib.send_value(channel,255)
        data=bytes(lib.at(channel,i) for i in range(lib.size(channel)))
        assert data[0]==(253 if enabled and channel==0 else 254)
        assert m.MAVLink(None).parse_char(data).get_type()=="PARAM_VALUE"
        count+=1

# Apply sanitizer coverage to actual helper implementation, not a Python model.
source=(out/"integration.cpp").read_text()
source += r'''
int main() {
    uint32_t rng=0x52454e4f;
    for (unsigned i=0; i<500000; ++i) {
        rng^=rng<<13; rng^=rng>>17; rng^=rng<<5;
        clock_ms(i / 4); feed((rng>>16)&1, rng&255);
        if (i%997==0) reset(0);
    }
    // Explicitly exercise every payload length and all flag bytes, with
    // embedded v1/v2 start markers in otherwise unsupported frames.
    for (unsigned len=0; len<256; ++len) for (unsigned flags=0; flags<256; ++flags) {
        reset(0); feed(0,0xfd); feed(0,len); feed(0,flags);
        for (unsigned i=0; i<7+len+2+((flags&1)?13:0); ++i) feed(0,(i&1)?0xfe:0xfd);
    }
}
'''
(out/"fuzz.cpp").write_text(source)
inc=pathlib.Path(sys.argv[1]).resolve()/"libraries/GCS_MAVLink/include/mavlink/v1.0"
subprocess.run(["c++","-std=c++11","-O1","-g","-fsanitize=address,undefined",
    "-fno-omit-frame-pointer","-I",str(inc),str(out/"fuzz.cpp"),"-o",str(out/"fuzz")],check=True)
# LeakSanitizer is unavailable in ptraced runners; ASan/UBSan still check
# bounds/use-after-free/undefined behavior. This parser has no heap allocations.
subprocess.run([str(out/"fuzz")],check=True,env={**os.environ,"ASAN_OPTIONS":"detect_leaks=0"})
report={"rc11_additional_wire_checks":count,"random_bytes":500000,
    "length_flag_combinations":65536,"sanitizers":["address","undefined"],
    "seed":"0x52454e4f","hardware_tested":False,"leak_sanitizer":False,
    "note":"Includes earlier RC7-9 suite separately; not independent flight trials."}
(out/"rc11-protocol.json").write_text(json.dumps(report,indent=2)+"\n")
print(json.dumps(report,indent=2))
