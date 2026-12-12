#!/usr/bin/env python3
"""Exercise the exact RX core against pymavlink wire frames."""
import ctypes as C
import pathlib as P
import subprocess
import sys
from pymavlink.dialects.v20 import ardupilotmega as m
out=P.Path(sys.argv[1]).resolve()
out.mkdir(parents=True,exist_ok=True)
here=P.Path(__file__).resolve().parent
cpp=out/"rx_test.cpp"
cpp.write_text(r'''
#include "renova_rx_probe.h"
extern "C" {
static RenovaRx s;
static uint8_t payload[22];
void start() { memset(payload,0xa5,sizeof(payload)); renova_rx_start(s); }
uint8_t feed(uint8_t c) { return renova_rx_byte(s,c,payload); }
uint8_t get(uint8_t i) { return payload[i]; }
uint8_t ident() { return s.id; }
}
''')
so=out/"rx_test.so"
subprocess.run(["c++","-std=c++11","-Wall","-Wextra","-Werror","-shared","-fPIC","-O2","-I",str(here),str(cpp),"-o",str(so)],check=True)
lib=C.CDLL(str(so))
lib.feed.argtypes=[C.c_uint8]; lib.feed.restype=C.c_uint8
lib.get.argtypes=[C.c_uint8]; lib.get.restype=C.c_uint8
lib.ident.restype=C.c_uint8
def frame(msg,seq=0,signed=False):
    mav=m.MAVLink(None,srcSystem=255,srcComponent=190)
    mav.seq=seq
    if signed:
        mav.signing.secret_key=b"r"*32
        mav.signing.sign_outgoing=True
        mav.signing.link_id=1
        mav.signing.timestamp=42
    return msg.pack(mav)
def check(wire,wanted,expected=None):
    assert wire[0]==253
    lib.start()
    results=[lib.feed(x) for x in wire[1:]]
    assert results[:-1]==[0]*(len(results)-1),(wire.hex(),results)
    assert results[-1]==wanted,(wire.hex(),results[-1],wanted)
    assert lib.get(20)==0xa5 and lib.get(21)==0xa5
    if expected is not None:
        assert bytes(lib.get(i) for i in range(len(expected)))==expected
count=0
for seq in range(256):
    for msg,n in [(m.MAVLink_param_request_list_message(1,1),2),
                  (m.MAVLink_param_request_list_message(1,0),2),
                  (m.MAVLink_param_request_read_message(1,1,b"SYSID_THISMAV",-1),20),
                  (m.MAVLink_param_request_read_message(1,1,b"",0),20)]:
        f=frame(msg,seq)
        check(f,1,f[10:-2].ljust(n,b"\x00"))
        check(f[:-1]+bytes([f[-1]^1]),2)
        count+=2
for msg in [m.MAVLink_heartbeat_message(6,8,0,0,0,3),
            m.MAVLink_param_set_message(1,1,b"TEST",1.0,9),
            m.MAVLink_command_long_message(1,1,400,0,1,0,0,0,0,0,0),
            m.MAVLink_file_transfer_protocol_message(0,1,1,[0xfe]*251)]:
    check(frame(msg),2);count+=1
check(frame(m.MAVLink_param_request_list_message(1,1),signed=True),2);count+=1
# Unsupported incompatibility bit and high message ID: consume whole frame.
f=bytearray(frame(m.MAVLink_param_request_list_message(1,1)))
f[2]=2; check(f,2);count+=1
f=bytearray(frame(m.MAVLink_param_request_list_message(1,1)))
f[8]=1; check(f,2);count+=1
print(f"{count} RX frame tests passed, including CRC faults, truncated payload restoration, denied writes/commands, signed and oversized frames.")
