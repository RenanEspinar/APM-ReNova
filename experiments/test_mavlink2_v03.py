#!/usr/bin/env python3
"""Exercise the patched upstream MAVLink helper on a host, with mocked UART.
No firmware or flight commands are sent to hardware.
"""
import ctypes as C
import pathlib as P
import subprocess
import sys
from pymavlink.dialects.v20 import ardupilotmega as m
root=P.Path(sys.argv[1]).resolve()
out=P.Path(sys.argv[2]).resolve()
out.mkdir(parents=True,exist_ok=True)
inc=root/"libraries/GCS_MAVLink/include/mavlink/v1.0"
src=out/"integration.cpp"
src.write_text(r'''
#include <stddef.h>
#include <stdint.h>
#include <cmath>
#include <vector>
#define MAVLINK_SEPARATE_HELPERS
#define MAVLINK_USE_CONVENIENCE_FUNCTIONS
#define MAVLINK_MAX_PAYLOAD_LEN 104
#define MAVLINK_COMM_NUM_BUFFERS 2
#include "mavlink_types.h"
static std::vector<uint8_t> tx[2];
static uint16_t room=255;
mavlink_system_t mavlink_system={1,1,0,0,0,0};
static void comm_send_ch(mavlink_channel_t ch,uint8_t b) { tx[ch].push_back(b); }
static uint16_t comm_get_txspace(mavlink_channel_t) { return room; }
#include "ardupilotmega/mavlink.h"
static uint32_t mock_ms=0;
static uint32_t renova_now_ms() { return mock_ms; }
static bool mock_v2=true;
bool renova_use_mavlink2() { return mock_v2; }
#include "mavlink_helpers.h"
static mavlink_message_t msg;
static mavlink_status_t status;
extern "C" {
void set_usb_v2(uint8_t enabled) { mock_v2=enabled; }
int feed(uint8_t ch,uint8_t b) {
    if (!mavlink_parse_char(ch,b,&msg,&status)) return -1;
    return msg.msgid;
}
uint8_t field(uint8_t i) { return (uint8_t)_MAV_PAYLOAD(&msg)[i]; }
uint8_t length() { return msg.len; }
uint8_t sequence() { return msg.seq; }
uint8_t sender() { return msg.sysid; }
void reset(uint8_t ch) { mavlink_reset_channel_status(ch); }
void clock_ms(uint32_t t) { mock_ms=t; }
void send_telemetry(uint8_t ch,uint8_t id,uint8_t len,uint8_t extra) {
    room=255; tx[ch].clear(); char payload[104]={0};
    payload[0]=1;
    _mav_finalize_message_chan_send((mavlink_channel_t)ch,id,payload,len,extra);
}
void send_value(uint8_t ch,uint16_t space) {
    room=space; tx[ch].clear();
    const char param_id[16]="SYSID_THISMAV";
    mavlink_msg_param_value_send((mavlink_channel_t)ch,param_id,1.0f,MAV_PARAM_TYPE_INT8,40,0);
}
int size(uint8_t ch) { return tx[ch].size(); }
uint8_t at(uint8_t ch,uint16_t i) { return tx[ch][i]; }
}
''')
so=out/"integration.so"
subprocess.run(["c++","-std=gnu++11","-O2","-fPIC","-shared","-I",str(inc),str(src),"-o",str(so)],check=True)
lib=C.CDLL(str(so))
lib.feed.argtypes=[C.c_uint8,C.c_uint8];lib.feed.restype=C.c_int
lib.field.argtypes=[C.c_uint8];lib.field.restype=C.c_uint8
lib.length.restype=C.c_uint8
lib.sequence.restype=C.c_uint8
lib.sender.restype=C.c_uint8
lib.send_value.argtypes=[C.c_uint8,C.c_uint16]
lib.at.argtypes=[C.c_uint8,C.c_uint16];lib.at.restype=C.c_uint8
lib.clock_ms.argtypes=[C.c_uint32]
lib.send_telemetry.argtypes=[C.c_uint8,C.c_uint8,C.c_uint8,C.c_uint8]
def wire(msg,seq,v1=False):
    g=m.MAVLink(None,srcSystem=255,srcComponent=190)
    g.seq=seq
    return msg.pack(g,force_mavlink1=v1)
def feed(ch,b):
    return [v for x in b if (v:=lib.feed(ch,x))>=0]
def accepted(ch,msg,seq,v1):
    f=wire(msg,seq,v1)
    assert feed(ch,f)==[msg.id],(ch,seq,f.hex())
    assert lib.sequence()==seq and lib.sender()==255
    h=6 if v1 else 10
    n=20 if msg.id==20 else 2
    assert lib.length()==n
    assert bytes(lib.field(i) for i in range(n))==f[h:-2].ljust(n,b"\x00")
count=0
for seq in range(256):
    req=m.MAVLink_param_request_read_message(1,1,b"SYSID_THISMAV",-1)
    listing=m.MAVLink_param_request_list_message(1,1)
    accepted(0,req,seq,False)
    accepted(0,listing,seq,True)
    accepted(1,req,seq,True)
    count+=3
    f=wire(listing,seq)
    assert feed(0,f[:-1]+bytes([f[-1]^1]))==[]
    accepted(0,listing,seq,False)
    count+=2
    # Interleave channels while a USB MAVLink2 frame is incomplete.
    assert feed(0,f[:5])==[]
    accepted(1,listing,seq,True)
    assert feed(0,f[5:])==[21]
    count+=2
    # Unsupported frame with embedded start markers must not dispatch.
    bad=wire(m.MAVLink_file_transfer_protocol_message(0,1,1,[0xfe]*251),seq)
    assert feed(0,bad)==[]
    accepted(0,listing,seq,False)
    count+=2
# Explicit channel reset after an incomplete frame.
assert feed(0,wire(listing,0)[:7])==[]
lib.reset(0)
accepted(0,listing,0,True)
accepted(0,listing,0,False)
count+=2
# Confirm actual patched convenience TX helper emits decodable replies.
for ch,space,magic in [(0,255,253),(0,34,254),(1,255,254)]:
    lib.send_value(ch,space)
    b=bytes(lib.at(ch,i) for i in range(lib.size(ch)))
    assert b[0]==magic,b.hex()
    parser=m.MAVLink(None)
    received=parser.parse_char(b)
    assert received is not None and received.get_type()=="PARAM_VALUE"
    assert received.param_value==1 and received.param_count==40
    count+=1
# Inactivity recovery, including unsigned 32-bit clock rollover.
for start in (1000,0xffffff80):
    lib.reset(0); lib.clock_ms(start)
    f=wire(listing,4)
    assert feed(0,f[:7])==[]
    lib.clock_ms((start+249)&0xffffffff)
    assert feed(0,f[7:])==[21]
    count+=1
    lib.reset(0); lib.clock_ms(start)
    assert feed(0,f[:7])==[]
    lib.clock_ms((start+250)&0xffffffff)
    accepted(0,listing,5,False)
    count+=1
    lib.reset(0); lib.clock_ms(start)
    assert feed(0,f[:7])==[]
    lib.clock_ms((start+250)&0xffffffff)
    accepted(0,listing,6,True)
    count+=1
# Check expanded telemetry against the reference dialect decoder.
for ident,n in [(0,9),(1,31),(2,12),(24,30),(30,28),(33,28),(74,20),(152,4)]:
    for ch,magic in [(0,253),(1,254)]:
        cls=m.mavlink_map[ident]
        lib.send_telemetry(ch,ident,n,cls.crc_extra)
        b=bytes(lib.at(ch,i) for i in range(lib.size(ch)))
        assert b[0]==magic
        rx=m.MAVLink(None).parse_char(b)
        assert rx is not None and rx.get_msgId()==ident
        count+=1
print(f"{count} integration checks passed: mixed wire versions, channel isolation, CRC rejection, explicit reset and TX reply decode.")
print("Host UART mock only: no physical device, timing, full GCS parameter enumeration or flight validation.")
