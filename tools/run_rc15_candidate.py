#!/usr/bin/env python3
"""Rebuild reference images and RC15 with logs, audited source and provenance.

Requires avr-gcc 4.8.1, gawk, make, c++, simavr and pymavlink 2.4.49.
Uses fresh output directories; never modifies the supplied upstream checkout.
"""
import argparse
import hashlib
import json
import os
import pathlib
import re
import shutil
import subprocess
import sys
import tarfile
import time
from audit_rc15_candidate import UPSTREAM, BUILD_FLAGS, audit, read_hex

REPO=pathlib.Path(__file__).resolve().parents[1]

def sha(path): return hashlib.sha256(path.read_bytes()).hexdigest()

def run(args,log,cwd=REPO,timeout=600):
    print("Running",log.name,flush=True)
    log.parent.mkdir(parents=True,exist_ok=True)
    with log.open("w") as f:
        result=subprocess.run([str(x) for x in args],cwd=cwd,stdout=f,stderr=subprocess.STDOUT,timeout=timeout)
    if result.returncode:
        print(log.read_text()[-12000:],flush=True)
        raise RuntimeError(f"Command failed ({result.returncode}); see {log}")

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--upstream",type=pathlib.Path,required=True)
    p.add_argument("--arduino",type=pathlib.Path,required=True)
    p.add_argument("--out",type=pathlib.Path,required=True)
    p.add_argument("--references",action="store_true",help="also rebuild original, RC9 and RC10")
    a=p.parse_args();a.upstream=a.upstream.resolve();a.arduino=a.arduino.resolve();a.out=a.out.resolve()
    if a.out.exists():raise RuntimeError("Output already exists; select a fresh directory")
    compiler=subprocess.check_output(["avr-gcc","--version"],text=True)
    if "4.8.1" not in compiler.splitlines()[0]:raise RuntimeError("Pinned avr-gcc 4.8.1 required")
    import pymavlink
    if pymavlink.__version__!="2.4.49":raise RuntimeError("pymavlink 2.4.49 required")
    boards=a.arduino/"hardware/arduino/boards.txt"
    if sha(boards)!="03d9fda241b231e8229d8388b24a3e4fb93cae647cfb5034212c5f9e7182d069":
        raise RuntimeError("Arduino 1.0.5 boards.txt checksum mismatch")
    a.out.mkdir(parents=True);evidence=a.out/"evidence";evidence.mkdir();firmware=a.out/"firmware";firmware.mkdir()
    provenance={"upstream_sha":UPSTREAM,"renova_commit":subprocess.check_output(["git","rev-parse","HEAD"],cwd=REPO,text=True).strip(),
        "renova_dirty":bool(subprocess.check_output(["git","status","--porcelain"],cwd=REPO)),
        "compiler":compiler,"build_flags":BUILD_FLAGS,"python":sys.version,"pymavlink":pymavlink.__version__,"boards_sha256":sha(boards),
        "started_utc":time.strftime("%Y-%m-%dT%H:%M:%SZ",time.gmtime()),
        "implementation_files":{str(f.relative_to(REPO)):sha(f) for folder in ("experiments","tools","tests")
             for f in sorted((REPO/folder).rglob("*")) if f.is_file() and "__pycache__" not in f.parts},
        "hardware_tested":False}
    (evidence/"provenance.json").write_text(json.dumps(provenance,indent=2)+"\n")
    variants=("baseline","rc9","rc10","rc11","rc12","rc13","rc14","rc15") if a.references else ("rc15",)
    results={}
    for v in variants:
        src=a.out/(v+"-source");build=a.out/(v+"-build");ev=evidence/v;ev.mkdir()
        run(["git","clone","--shared","--no-checkout",a.upstream,src],ev/"checkout.log")
        run(["git","checkout","--detach",UPSTREAM],ev/"checkout-revision.log",cwd=src)
        if v!="baseline":run([sys.executable,REPO/"experiments"/f"integrate_renova_{v}_full.py",src],ev/"integration.log")
        run(["git","diff","--check"],ev/"diff-check.log",cwd=src)
        run(["make","-C",src/"ArduCopter","configure"],ev/"configure.log")
        run(["make","-C",src/"ArduCopter","-j2","apm2-quad",f"ARDUINO={a.arduino}",f"BUILDROOT={build}"]+BUILD_FLAGS,ev/"build.log")
        sections=subprocess.check_output(["avr-size","-A",build/"ArduCopter.elf"],text=True)
        (ev/"sections.txt").write_text(sections)
        sizes={p[0]:int(p[1]) for s in sections.splitlines() if len(p:=s.split())>=3 and p[1].isdigit()}
        results[v]={"flash_bytes":sizes.get(".text",0)+sizes.get(".data",0),
            "static_sram_bytes":sum(sizes.get(k,0) for k in (".data",".bss",".noinit")),
            "hex":read_hex(build/"ArduCopter.hex")}
        for suffix in ("hex","elf","map"):
            shutil.copy2(build/f"ArduCopter.{suffix}",firmware/f"APM-ReNova-{'rc16' if v=='rc15' else v}-Full-{'MS5611' if v=='baseline' else 'MS5607'}.{suffix}")
        # A timeout is expected: only explicit startup text constitutes this smoke check.
        print("Linked image",results[v],flush=True)
        log=ev/"emulation.log"
        with log.open("w") as f:
            sim=subprocess.run(["timeout","--signal=INT","--kill-after=5s","15s","simavr","-m","atmega2560","-f","16000000",build/"ArduCopter.hex"],stdout=f,stderr=subprocess.STDOUT)
        text=log.read_text();banner="Init ArduCopter V3.2.1"+(f" ReNova {'RC16' if v=='rc15' else v.upper()} Full" if v!="baseline" else "")
        if sim.returncode not in (0,124) or banner not in text or "Free RAM:" not in text:
            raise RuntimeError(f"Bare-MCU startup text absent or emulator failed: {log}")
        results[v]["emulator"]={"exit_code":sim.returncode,"initial_free_ram_reported":int(re.search(r"Free RAM:\s*(\d+)",text).group(1)),
            "scope":"bare MCU startup messages only; no sensor models, peak stack or successful flight boot"}
        if v=="rc10":run([sys.executable,REPO/"experiments/test_renova_rc10_full.py",src,ev/"protocol"],ev/"protocol.log")
        if v=="rc9":run([sys.executable,REPO/"experiments/test_renova_rc9_full.py",src,ev/"protocol"],ev/"protocol.log")
        if v!="rc15":continue
        results[v]["audit"]=audit(src,build,ev/"audit",a.arduino)
        stack_files=sorted(build.rglob("*.su"))
        (ev/"stack-usage.txt").write_text("".join(f.read_text() for f in stack_files))
        # Rebuild in a second path. Debug ELF embeds paths; compare flash HEX.
        repeat_src=a.out/"repeat-source";repeat_build=a.out/"repeat-build"
        run(["git","clone","--shared","--no-checkout",a.upstream,repeat_src],ev/"repeat-checkout.log")
        run(["git","checkout","--detach",UPSTREAM],ev/"repeat-revision.log",cwd=repeat_src)
        run([sys.executable,REPO/"experiments/integrate_renova_rc15_full.py",repeat_src],ev/"repeat-integration.log")
        run(["make","-C",repeat_src/"ArduCopter","configure"],ev/"repeat-configure.log")
        run(["make","-C",repeat_src/"ArduCopter","-j2","apm2-quad",f"ARDUINO={a.arduino}",f"BUILDROOT={repeat_build}"]+BUILD_FLAGS,ev/"repeat-build.log")
        same=sha(build/"ArduCopter.hex")==sha(repeat_build/"ArduCopter.hex")
        repeat={"identical_hex":same,"first":sha(build/"ArduCopter.hex"),"second":sha(repeat_build/"ArduCopter.hex"),
            "scope":"two clean local builds, different paths, same toolchain and source"}
        (ev/"repeatability.json").write_text(json.dumps(repeat,indent=2)+"\n")
        if not same:raise RuntimeError("Clean rebuild changed firmware bytes; inspect repeatability.json")
        for script,folder in [("test_renova_rc13_full.py","protocol"),("test_rc16_switch.py","switch"),("test_rc15_motor_map.py","motor-map"),("test_rc12_calibration.py","calibration"),
            ("test_renova_rc1.py","telemetry"),("test_ms5607_compensation.py","barometer"),
            ("test_renova_rc5_lite.py","battery"),("parameter_transfer_lab.py","parameter-lab")]:
            run([sys.executable,REPO/"experiments"/script,src,ev/folder],ev/(folder+".log"))
        run([sys.executable,"-m","unittest","discover","-s","tests","-v"],ev/"offline-tests.log")
        run([sys.executable,REPO/"experiments/mavlink2_tx_probe.py","--out",ev/"isolated-codec"],ev/"isolated-codec.log")
        run([sys.executable,REPO/"experiments/test_mavlink2_rx.py",ev/"isolated-rx"],ev/"isolated-rx.log")
        # Full corresponding source, including generated headers and licenses.
        with tarfile.open(a.out/"RC16-corresponding-source.tar.gz","w:gz") as tar:
            for f in sorted(src.rglob("*")):
                if f.is_file() and ".git" not in f.relative_to(src).parts:
                    tar.add(f,arcname="upstream/"+str(f.relative_to(src)))
            for folder in ("experiments","tools","tests","docs",".github"):
                for f in sorted((REPO/folder).rglob("*")):
                    if f.is_file() and "__pycache__" not in f.parts:
                        tar.add(f,arcname="renova/"+str(f.relative_to(REPO)))
            for name in ("README.md","LICENSE"):
                if (REPO/name).exists():tar.add(REPO/name,arcname="renova/"+name)
    (evidence/"comparison.json").write_text(json.dumps(results,indent=2)+"\n")
    files=list(firmware.iterdir())+[a.out/"RC16-corresponding-source.tar.gz"]
    (a.out/"SHA256SUMS.txt").write_text("".join(f"{sha(f)}  {f.relative_to(a.out)}\n" for f in sorted(files)))
    print("PASS: software gates; physical validation remains pending.")

if __name__=="__main__":main()
