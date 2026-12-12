#!/usr/bin/env python3
"""Parameter transfer lab: actual patched MAVLink helpers + synthetic parameter table.
No physical serial port, no parameter writes or flight commands.
Not a test of AP_Param, EEPROM, scheduler timing or Mission Planner itself.
"""
import ctypes as C
import json
import pathlib as P
import random
import runpy
import subprocess
import sys
from pymavlink.dialects.v20 import ardupilotmega as m

root=P.Path(sys.argv[1]).resolve()
out=P.Path(sys.argv[2]).resolve()
out.mkdir(parents=True,exist_ok=True)
here=P.Path(__file__).resolve().parent
# Reuse the existing tested host UART shim; extend only the synthetic lab interface.
source=(here/"test_mavlink2_v03.py").read_text().split("src.write_text(r'''",1)[1].split("''')",1)[0]
anchor='int size(uint8_t ch) { return tx[ch].size(); }'
assert source.count(anchor)==1
source=source.replace(anchor,'''void send_fixture(uint16_t idx,uint16_t count,float value,uint16_t space) {
    char id[16]={0};
    // Stable 6-character fixture ID, no actual autopilot parameter names.
    id[0]='T'; id[1]='_';
    for(int j=5;j>=2;--j) { id[j]='0'+idx%10; idx/=10; }
    uint16_t index=(id[2]-'0')*1000+(id[3]-'0')*100+(id[4]-'0')*10+(id[5]-'0');
    room=space; tx[0].clear();
    mavlink_msg_param_value_send(MAVLINK_COMM_0,id,value,MAV_PARAM_TYPE_REAL32,count,index);
}
'''+anchor)
src=out/"parameter_lab.cpp"
src.write_text(source)
so=out/"parameter_lab.so"
inc=root/"libraries/GCS_MAVLink/include/mavlink/v1.0"
subprocess.run(["c++","-std=gnu++11","-O2","-fPIC","-shared","-I",str(inc),str(src),"-o",str(so)],check=True)
lib=C.CDLL(str(so))
lib.feed.argtypes=[C.c_uint8,C.c_uint8];lib.feed.restype=C.c_int
lib.field.argtypes=[C.c_uint8];lib.field.restype=C.c_uint8
lib.send_fixture.argtypes=[C.c_uint16,C.c_uint16,C.c_float,C.c_uint16]
lib.size.argtypes=[C.c_uint8];lib.size.restype=C.c_int
lib.at.argtypes=[C.c_uint8,C.c_uint16];lib.at.restype=C.c_uint8
lib.reset.argtypes=[C.c_uint8]
lib.clock_ms.argtypes=[C.c_uint32]

def fixture(index):
    return index*0.125-32.0

def run_session(count,loss,corruption,seed):
    rng=random.Random(seed)
    gcs=m.MAVLink(None,srcSystem=255,srcComponent=190)
    decoder=m.MAVLink(None)
    decoder.robust_parsing=True
    received={}
    stats=dict(parameters=count,loss_probability=loss,corruption_probability=corruption,
               seed=seed,requests=0,reply_frames=0,lost=0,corrupt=0,duplicates=0,
               v1_replies=0,v2_replies=0,rounds=0)
    lib.reset(0)
    lib.clock_ms(0)
    def request(msg):
        wire=msg.pack(gcs)
        gcs.seq=(gcs.seq+1)&255
        results=[r for b in wire if (r:=lib.feed(0,b))>=0]
        assert results==[msg.id],(msg.id,results)
        stats["requests"]+=1
        if msg.id==20:
            idx=lib.field(0)|(lib.field(1)<<8)
            assert idx==msg.param_index
        return results[0]
    def reply(index,inject=True):
        # Model v1 fallback under tight but sufficient legacy UART room.
        lib.send_fixture(index,count,fixture(index),34 if index%7==0 else 255)
        frame=bytes(lib.at(0,i) for i in range(lib.size(0)))
        assert frame[0] in (253,254)
        stats["reply_frames"]+=1
        stats["v2_replies" if frame[0]==253 else "v1_replies"]+=1
        if inject and rng.random()<loss:
            stats["lost"]+=1
            return
        if inject and rng.random()<corruption:
            frame=frame[:-1]+bytes([frame[-1]^1])
            stats["corrupt"]+=1
        # A frame is delivered in small arbitrary UART read chunks.
        i=0
        while i<len(frame):
            n=rng.randint(1,11)
            msg=decoder.parse_char(frame[i:i+n])
            i+=n
            if msg is None or msg.get_type()=="BAD_DATA": continue
            assert msg.get_type()=="PARAM_VALUE"
            idx=msg.param_index
            assert 0<=idx<count and msg.param_count==count
            assert msg.param_id==f"T_{idx:04d}"
            assert msg.param_value==fixture(idx)
            if idx in received: stats["duplicates"]+=1
            received[idx]=msg.param_value
    request(m.MAVLink_param_request_list_message(1,1))
    for i in range(count):
        reply(i)
        if i%29==0: reply(i)
    # Recover missing parameter indices via read requests, bounded by rounds.
    for r in range(1,21):
        missing=sorted(set(range(count))-received.keys())
        if not missing: break
        stats["rounds"]=r
        for i in missing:
            request(m.MAVLink_param_request_read_message(1,1,b"",i))
            reply(i)
    stats["received"]=len(received)
    assert len(received)==count,stats
    return stats

results=[]
for count in (64,256,512):
    for loss,corrupt in ((0.0,0.0),(0.05,0.01),(0.2,0.05)):
        for seed in (11,29,73):
            results.append(run_session(count,loss,corrupt,seed))
report={"scope":"patched protocol helpers with synthetic parameter table, deterministic fault injection; no physical device or actual GCS application",
        "sessions":results,"completed":len(results),"total_parameters":sum(x["parameters"] for x in results),
        "reply_frames":sum(x["reply_frames"] for x in results),"lost_frames":sum(x["lost"] for x in results),
        "corrupt_frames":sum(x["corrupt"] for x in results),"max_retry_rounds":max(x["rounds"] for x in results)}
(out/"parameter-lab.json").write_text(json.dumps(report,indent=2)+"\n")
print(json.dumps({k:v for k,v in report.items() if k!="sessions"},indent=2))
