#!/usr/bin/env python3
"""Independent read-only MAVLink 2 encoding vectors for an AVR-sized codec."""
import ctypes
import pathlib
import subprocess
import tempfile
from pymavlink.dialects.v20 import ardupilotmega as m

SOURCE = r"""
#include <stdint.h>
#include <stddef.h>
typedef void (*sink_t)(uint8_t, void *);
static uint16_t accumulate(uint16_t crc, uint8_t byte) {
    uint8_t tmp = byte ^ (uint8_t)crc;
    tmp ^= (uint8_t)(tmp << 4);
    return (crc >> 8) ^ ((uint16_t)tmp << 8) ^
           ((uint16_t)tmp << 3) ^ (tmp >> 4);
}
static void emit(sink_t sink, void *ctx, uint16_t *crc, uint8_t byte) {
    *crc = accumulate(*crc, byte);
    sink(byte, ctx);
}
/* Unsigned MAVLink2; only legacy 8-bit IDs, payload <= 104.
 * Caller supplies payload in wire order and dialect CRC extra.
 * No receiving, signing, command handling or flight integration.
 */
uint8_t renova_encode(uint8_t id, const uint8_t *payload, uint8_t len,
                      uint8_t seq, uint8_t sys, uint8_t comp, uint8_t extra,
                      sink_t sink, void *ctx) {
    uint16_t crc = 0xffff;
    uint8_t i;
    if (!sink || !payload || !len || len > 104) return 0;
    while (len > 1 && payload[len-1] == 0) --len;
    sink(0xfd, ctx);
    emit(sink,ctx,&crc,len);
    emit(sink,ctx,&crc,0);
    emit(sink,ctx,&crc,0);
    emit(sink,ctx,&crc,seq);
    emit(sink,ctx,&crc,sys);
    emit(sink,ctx,&crc,comp);
    emit(sink,ctx,&crc,id);
    emit(sink,ctx,&crc,0);
    emit(sink,ctx,&crc,0);
    for (i=0;i<len;++i) emit(sink,ctx,&crc,payload[i]);
    crc = accumulate(crc,extra);
    sink((uint8_t)crc,ctx);
    sink((uint8_t)(crc>>8),ctx);
    return len+12;
}
"""
def main():
    import argparse
    ap=argparse.ArgumentParser()
    ap.add_argument("--out", type=pathlib.Path, required=True)
    args=ap.parse_args()
    args.out.mkdir(parents=True,exist_ok=True)
    src=args.out/"codec.c"
    src.write_text(SOURCE)
    lib=args.out/"codec.so"
    subprocess.run(["cc","-shared","-fPIC","-Wall","-Wextra","-Werror","-O2",str(src),"-o",str(lib)],check=True)
    cb_type=ctypes.CFUNCTYPE(None,ctypes.c_uint8,ctypes.c_void_p)
    fn=ctypes.CDLL(str(lib.resolve())).renova_encode
    fn.argtypes=[ctypes.c_uint8,ctypes.POINTER(ctypes.c_uint8),ctypes.c_uint8,
                 ctypes.c_uint8,ctypes.c_uint8,ctypes.c_uint8,ctypes.c_uint8,cb_type,ctypes.c_void_p]
    fn.restype=ctypes.c_uint8
    def encode(id,payload,seq,sys,comp,extra):
        data=[]
        callback=cb_type(lambda b,ctx:data.append(b))
        array=(ctypes.c_uint8*len(payload))(*payload)
        n=fn(id,array,len(payload),seq,sys,comp,extra,callback,None)
        assert n==len(data)
        return bytes(data)
    count=0
    for seq in range(256):
        for custom in (0,1,0xffffffff):
            msg=m.MAVLink_heartbeat_message(2,3,0,custom,4,3)
            mav=m.MAVLink(None,srcSystem=1,srcComponent=1)
            mav.seq=seq
            expected=msg.pack(mav)
            payload=expected[10:-2]
            actual=encode(msg.id,payload,seq,1,1,msg.crc_extra)
            assert actual==expected,(seq,custom,actual.hex(),expected.hex())
            count+=1
        msg=m.MAVLink_attitude_message(seq,0.0,-0.5,1.0,0.0,0.0,0.0)
        mav=m.MAVLink(None,srcSystem=1,srcComponent=1)
        mav.seq=seq
        expected=msg.pack(mav)
        payload=expected[10:-2].ljust(28,b"\x00")
        assert encode(msg.id,payload,seq,1,1,msg.crc_extra)==expected
        count+=1
    assert encode(0,bytes(105),0,1,1,50)==b""
    assert encode(0,b"",0,1,1,50)==b""
    print(f"{count} wire-format comparisons passed; 2 invalid lengths rejected.")
    subprocess.run(["avr-gcc","-mmcu=atmega2560","-Os","-fstack-usage","-Wall","-Wextra","-Werror","-c",str(src),"-o",str(args.out/"codec.o")],check=True)
    subprocess.run(["avr-size","-A",str(args.out/"codec.o")],check=True)
    print("Object section sizes only; not linked firmware or measured peak SRAM.")
if __name__=="__main__":
    main()
