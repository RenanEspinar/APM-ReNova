#!/usr/bin/env python3
"""Read-only APM bench evidence recorder. No parameter writes or actuator commands.

Close Mission Planner before opening the same serial port. Remove propellers,
isolate motor power, and retain an independent parameter/firmware backup.
"""
import argparse
import collections
import hashlib
import json
import os
import pathlib
import struct
import time

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--port",required=True,help="e.g. COM14 or /dev/ttyACM0")
    p.add_argument("--baud",type=int,default=115200)
    p.add_argument("--seconds",type=int,default=1800)
    p.add_argument("--out",type=pathlib.Path,required=True)
    p.add_argument("--protocol",choices=("1","2"),default="1")
    p.add_argument("--hex",type=pathlib.Path,help="declared flashed HEX, not an automatic readback")
    p.add_argument("--hardware",required=True,help="board revision, barometer, GPS, power source")
    a=p.parse_args()
    if a.seconds<1:raise ValueError("seconds must be positive")
    if a.out.exists():raise FileExistsError("Use a new output folder to preserve raw evidence")
    if a.protocol=="2":os.environ["MAVLINK20"]="1"
    else:os.environ.pop("MAVLINK20",None)
    from pymavlink import mavutil
    a.out.mkdir(parents=True)
    summary={"status":"incomplete","hardware":a.hardware,"port":a.port,"baud":a.baud,
        "host_tx_protocol":a.protocol,"requested_seconds":a.seconds,"armed_abort":False,
        "started_utc":time.strftime("%Y-%m-%dT%H:%M:%SZ",time.gmtime()),
        "declared_firmware_sha256":hashlib.sha256(a.hex.read_bytes()).hexdigest() if a.hex else None,
        "firmware_readback_verified":False,"scope":"Host-observed traffic; interarrival is not MCU loop latency."}
    counts=collections.Counter();params={};expected=set();conflicts=[];bad=0
    min_free=None;max_gap=0;last_heartbeat=None;boot_times=[]
    link=None;start=time.monotonic();last_request=last_ping=start
    try:
        link=mavutil.mavlink_connection(a.port,baud=a.baud,source_system=255,source_component=190,
            dialect="ardupilotmega",autoreconnect=False)
        hb=link.wait_heartbeat(timeout=30)
        if hb is None:raise TimeoutError("No heartbeat within 30 seconds")
        if hb.base_mode & 128:summary["armed_abort"]=True;raise RuntimeError("Armed vehicle: capture stopped")
        target=hb.get_srcSystem();comp=hb.get_srcComponent()
        summary.update(target_system=target,target_component=comp)
        link.mav.param_request_list_send(target,comp)
        link.mav.request_data_stream_send(target,comp,0,2,1)
        start=time.monotonic();last_request=last_ping=start
        with (a.out/"telemetry.tlog").open("wb") as raw,(a.out/"packets.jsonl").open("w") as decoded:
            while time.monotonic()-start<a.seconds:
                now=time.monotonic()
                if now-last_ping>=1:
                    link.mav.heartbeat_send(6,8,0,0,4);last_ping=now
                msg=link.recv_match(blocking=True,timeout=.1)
                if msg is not None:
                    wall=time.time();data=msg.get_msgbuf()
                    raw.write(struct.pack(">Q",int(wall*1e6))+data)
                    kind=msg.get_type();counts[kind]+=1
                    decoded.write(json.dumps({"host_unix_s":wall,"elapsed_s":now-start,
                        "source_system":msg.get_srcSystem(),"source_component":msg.get_srcComponent(),
                        "packet":msg.to_dict()},default=lambda x:list(x) if isinstance(x,(bytes,bytearray)) else str(x))+"\n")
                    if kind=="BAD_DATA":bad+=1;continue
                    if msg.get_srcSystem()!=target or msg.get_srcComponent()!=comp:continue
                    if kind=="HEARTBEAT":
                        if last_heartbeat is not None:max_gap=max(max_gap,now-last_heartbeat)
                        last_heartbeat=now
                        if msg.base_mode&128:summary["armed_abort"]=True;raise RuntimeError("Vehicle became armed")
                    elif kind=="MEMINFO":min_free=msg.freemem if min_free is None else min(min_free,msg.freemem)
                    elif kind=="PARAM_VALUE":
                        if not 0<msg.param_count<=2000:raise RuntimeError("Invalid or unexpectedly large parameter count")
                        expected.add(msg.param_count)
                        if 0<=msg.param_index<msg.param_count:
                            entry={"id":str(msg.param_id),"value":msg.param_value,"type":msg.param_type}
                            old=params.get(msg.param_index)
                            if old and old["id"]!=entry["id"]:conflicts.append([msg.param_index,old,entry])
                            params[msg.param_index]=entry
                    if hasattr(msg,"time_boot_ms"):boot_times.append({"elapsed_s":now-start,"boot_ms":msg.time_boot_ms,"type":kind})
                if now-start>=5 and now-last_request>=.2 and len(expected)==1:
                    missing=sorted(set(range(next(iter(expected))))-params.keys())
                    if missing:link.mav.param_request_read_send(target,comp,b"",missing[0])
                    last_request=now
        summary["status"]="capture_complete"
    except BaseException as error:
        summary["error"]=str(error)
        raise
    finally:
        if link is not None:link.close()
        missing=sorted(set(range(next(iter(expected))))-params.keys()) if len(expected)==1 else None
        names=collections.Counter(entry["id"] for entry in params.values())
        duplicate_names=sorted(name for name,n in names.items() if n>1)
        summary.update(elapsed_seconds=time.monotonic()-start,packet_counts=dict(counts),bad_data_messages=bad,
            reported_parameter_counts=sorted(expected),unique_parameter_indices=len(params),
            missing_parameter_indices=missing,parameter_id_conflicts=conflicts,
            duplicate_parameter_names=duplicate_names,
            parameter_enumeration_complete=bool(expected) and len(expected)==1 and not missing and not conflicts and not duplicate_names,
            min_meminfo_free_bytes=min_free,largest_heartbeat_interarrival_seconds=max_gap,
            heartbeat_age_at_end_seconds=time.monotonic()-last_heartbeat if last_heartbeat is not None else None,
            peak_stack_measured=False,flight_validated=False)
        for name,obj in [("summary.json",summary),("parameters.json",params),("boot-times.json",boot_times)]:
            (a.out/name).write_text(json.dumps(obj,indent=2)+"\n")
        files=sorted(f for f in a.out.iterdir() if f.is_file())
        (a.out/"SHA256SUMS.txt").write_text("".join(f"{hashlib.sha256(f.read_bytes()).hexdigest()}  {f.name}\n" for f in files))
    print(json.dumps(summary,indent=2))

if __name__=="__main__":main()
