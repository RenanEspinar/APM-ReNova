#!/usr/bin/env python3
"""Fail-closed source, EEPROM IDs, feature, linked memory and HEX audit."""
import argparse
import hashlib
import json
import pathlib
import re
import shlex
import subprocess

UPSTREAM="36b405fb0b2b3ef77952e8c9f170dbcf1976cb30"
BUILD_FLAGS=["AVR_OPTFLAGS=-Os -frandom-seed=renova-avr-1 -fstack-usage"]
ALLOWED={"libraries/AP_Motors/AP_Motors_Class.h","libraries/AP_Motors/AP_Motors_Class.cpp","libraries/AP_Motors/AP_MotorsMatrix.cpp","ArduCopter/motors.pde","ArduCopter/radio.pde","ArduCopter/ArduCopter.pde","ArduCopter/GCS_Mavlink.pde",
    "ArduCopter/Parameters.h","ArduCopter/Parameters.pde",
    "libraries/AP_Baro/AP_Baro_MS5611.cpp","libraries/AP_GPS/AP_GPS.cpp",
    "libraries/AP_InertialSensor/AP_InertialSensor_UserInteract_MAVLink.h",
    "libraries/AP_InertialSensor/AP_InertialSensor_UserInteract_MAVLink.cpp",
    "libraries/GCS_MAVLink/GCS_MAVLink.cpp",
    "libraries/GCS_MAVLink/GCS_Common.cpp",
    "libraries/GCS_MAVLink/include/mavlink/v1.0/common/mavlink_msg_battery_status.h",
    "libraries/GCS_MAVLink/include/mavlink/v1.0/mavlink_helpers.h"}
FEATURES={"CAMERA":"ENABLED","MOUNT":"ENABLED","LOGGING_ENABLED":"ENABLED",
    "AUTOTUNE_ENABLED":"ENABLED","POSHOLD_ENABLED":"ENABLED","AC_FENCE":"ENABLED",
    "CONFIG_SONAR":"ENABLED","CLI_ENABLED":"DISABLED","AC_RALLY":"DISABLED",
    "PARACHUTE":"DISABLED","FRSKY_TELEM_ENABLED":"DISABLED","OPTFLOW":"DISABLED",
    "SPRAYER":"DISABLED","EPM_ENABLED":"DISABLED","AP_TERRAIN_AVAILABLE":"0",
    "MAIN_LOOP_RATE":"100","MAVLINK_MAX_PAYLOAD_LEN":"104","INS_MAX_INSTANCES":"1"}

def check(condition,message):
    if not condition: raise RuntimeError(message)

def output(args,**kwargs):
    return subprocess.check_output([str(x) for x in args],text=True,**kwargs)

def enum_ids(text):
    text=re.sub(r"//[^\n]*|/\*.*?\*/","",text,flags=re.S)
    body=re.search(r"enum\s*\{(.*?)\};",text,re.S).group(1)
    ids={};value=-1
    for entry in body.split(","):
        entry=entry.strip()
        if not entry:continue
        parts=entry.split("=");value=int(parts[1].strip()) if len(parts)==2 else value+1
        ids[parts[0].strip()]=value
    check(len(set(ids.values()))==len(ids),"duplicate EEPROM parameter key")
    return ids

def read_hex(path,limit=253952):
    memory={};base=0;eof=False
    for line in path.read_text().splitlines():
        check(not eof and line.startswith(":"),"HEX record after EOF or bad start")
        b=bytes.fromhex(line[1:]);check(len(b)>=5,"short HEX record")
        n=b[0];address=int.from_bytes(b[1:3],"big");kind=b[3];data=b[4:-1]
        check(len(b)==n+5 and sum(b)%256==0,"HEX checksum/length")
        if kind==0:
            check(base+address+n<=limit,"HEX overlaps reserved bootloader")
            for i,x in enumerate(data):
                check(base+address+i not in memory,"HEX overlapping data")
                memory[base+address+i]=x
        elif kind==1:check(n==0 and address==0,"bad EOF");eof=True
        elif kind in (2,4):
            check(n==2 and address==0,"bad extended address")
            base=int.from_bytes(data,"big") << (4 if kind==2 else 16)
        else:raise RuntimeError(f"Unexpected HEX type {kind}")
    check(eof and memory,"HEX missing EOF/data")
    check(min(memory)==0,"HEX missing reset vector")
    return {"programmed_bytes":len(memory),"highest_address":max(memory),
            "application_limit":limit,"headroom":limit-max(memory)-1,
            "sha256":hashlib.sha256(path.read_bytes()).hexdigest()}

def audit(root,build,evidence,arduino):
    evidence.mkdir(parents=True,exist_ok=True)
    check(output(["git","-C",root,"rev-parse","HEAD"]).strip()==UPSTREAM,"wrong upstream")
    paths=output(["git","-C",root,"ls-files"]).splitlines()
    changed=set(output(["git","-C",root,"diff","--name-only"]).splitlines())
    check(changed<=ALLOWED,f"unexpected upstream changes: {changed-ALLOWED}")
    # Permit only the exact read-only descriptor guard in this newly touched file.
    common_path="libraries/GCS_MAVLink/GCS_Common.cpp"
    original_common=output(["git","-C",root,"show",f"{UPSTREAM}:{common_path}"])
    anchor="    // find the requested parameter\n    vp = AP_Param::find(key, &var_type);"
    check(original_common.count(anchor)==1,"ambiguous descriptor guard anchor")
    expected_common=original_common.replace(anchor,'    if (strcmp_P(key, PSTR("FLTMODE_CH")) == 0) return;\n'+anchor)
    expected_common=expected_common.replace('    if (strcmp_P(key, PSTR("FLTMODE_CH")) == 0) return;', '''    if (strcmp_P(key, PSTR("FLTMODE_CH")) == 0) return;
    if (strcmp_P(key, PSTR("RN_MOT_MAP")) == 0 &&
        (!(packet.param_value>=0 && packet.param_value<=23) ||
         packet.param_value!=(uint8_t)packet.param_value)) return;''')
    check((root/common_path).read_text()==expected_common,"unexpected changes in shared parameter handler")
    # Git hashes all tracked content; this detects edits throughout flight modes,
    # motors, failsafes, libraries and scheduler, not just selected substrings.
    manifest={p:hashlib.sha256((root/p).read_bytes()).hexdigest() for p in paths if (root/p).is_file()}
    (evidence/"source-manifest.json").write_text(json.dumps(manifest,sort_keys=True,indent=2)+"\n")
    original=output(["git","-C",root,"show",f"{UPSTREAM}:ArduCopter/Parameters.h"])
    current=(root/"ArduCopter/Parameters.h").read_text()
    old_ids,new_ids=enum_ids(original),enum_ids(current)
    check(all(new_ids.get(k)==v for k,v in old_ids.items()),"EEPROM IDs changed")
    check(new_ids["k_param_renova_usb_v2"]==119 and 119 not in old_ids.values(),"invalid new EEPROM ID")
    check(new_ids["k_param_renova_fltmode_ch"]==207 and 207 not in old_ids.values(),"invalid flight mode descriptor ID")
    check(new_ids["k_param_renova_ch7_arm"]==208 and 208 not in old_ids.values(),"invalid CH7 key")
    check(new_ids["k_param_renova_mot_map"]==209 and 209 not in old_ids.values(),"invalid motor map key")
    for key,number in {"k_param_rn7_lo":120,"k_param_rn7_min":121,"k_param_rn7_max":122,"k_param_rn7_cut":123,"k_param_rn7_ms":124}.items():
        check(new_ids[key]==number and number not in old_ids.values(),"CH7 EEPROM collision")
    check(set(new_ids)-set(old_ids)=={"k_param_renova_usb_v2","k_param_renova_fltmode_ch","k_param_renova_ch7_arm","k_param_renova_mot_map","k_param_rn7_lo","k_param_rn7_min","k_param_rn7_max","k_param_rn7_cut","k_param_rn7_ms"},"unexpected EEPROM additions")
    check("k_format_version = 120;" in current,"EEPROM format changed")
    check("ArduCopter/switches.pde" not in changed,"original RC5 switch logic changed")
    (evidence/"parameter-ids.json").write_text(json.dumps(new_ids,sort_keys=True,indent=2)+"\n")
    symbols=output(["avr-nm","-C","--defined-only",build/"ArduCopter.elf"])
    (evidence/"symbols.txt").write_text(symbols)
    required=["AP_Camera::trigger_pic(","AP_Mount::update_mount_position(","AP_Mission::update(",
        "DataFlash_APM2::", "AP_GPS_UBLOX::read(","AP_InertialSensor::calibrate_accel(",
        "AP_InertialSensor_UserInteract_MAVLink::blocking_read(","pre_arm_checks(",
        "arm_checks(","failsafe_check(","set_failsafe_radio(","autotune_attitude_control(",
        "set_mode(","one_hz_loop(","three_hz_loop("]
    missing=[name for name in required if name not in symbols]
    check(not missing,f"missing feature symbols: {missing}")
    section_text=output(["avr-size","-A",build/"ArduCopter.elf"])
    (evidence/"sections.txt").write_text(section_text)
    sections={p[0]:int(p[1]) for line in section_text.splitlines()
        if len(p:=line.split())>=3 and p[0].startswith(".") and p[1].isdigit()}
    flash=sections.get(".text",0)+sections.get(".data",0)
    static=sum(sections.get(k,0) for k in (".data",".bss",".noinit"))
    check(flash<=253952 and static<=5685,"memory regression budget exceeded")
    commands=output(["make","-C",root/"ArduCopter","-B","-n","apm2-quad","VERBOSE=1",
        f"ARDUINO={arduino}",f"BUILDROOT={build}"]+BUILD_FLAGS)
    (evidence/"commands.txt").write_text(commands)
    command=next(s for s in commands.splitlines() if "avr-g++ " in s and "ArduCopter.cpp " in s)
    args=shlex.split(command);args.remove("-c");i=args.index("-o");args[i:i+2]=[]
    macros=output(args+["-dM","-E"],cwd=root/"ArduCopter")
    (evidence/"macros.txt").write_text(macros)
    defined=dict(re.findall(r"^#define (\w+) (.*)$",macros,re.M))
    check(all(defined.get(k)==v for k,v in FEATURES.items()),
          f"compile feature drift: {[(k,defined.get(k),v) for k,v in FEATURES.items() if defined.get(k)!=v]}")
    result={"upstream":UPSTREAM,"tracked_source_files":len(manifest),"changed_tracked_files":sorted(changed),
        "unchanged_tracked_files":len(manifest)-len(changed),"features":FEATURES,
        "required_linked_symbols":required,"eeprom_existing_ids_preserved":len(old_ids),
        "new_parameter_ids":[119,120,121,122,123,124,207,208,209],"flash_bytes":flash,"static_sram_bytes":static,
        "sram_before_heap_stack":8192-static,"stack_peak_measured":False,
        "hex":read_hex(build/"ArduCopter.hex"),"flight_validated":False}
    (evidence/"audit.json").write_text(json.dumps(result,indent=2)+"\n")
    print(json.dumps(result,indent=2))
    return result

if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("root",type=pathlib.Path);p.add_argument("build",type=pathlib.Path)
    p.add_argument("evidence",type=pathlib.Path);p.add_argument("arduino",type=pathlib.Path);a=p.parse_args()
    audit(*(x.resolve() for x in (a.root,a.build,a.evidence,a.arduino)))
