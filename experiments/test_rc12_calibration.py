#!/usr/bin/env python3
"""Compile actual RC12 interaction and GCS calibration branches with a mock HAL.

Time is simulated. Sensor data and success/failure are injected; no physical IMU,
EEPROM, GCS UI, sensor solver convergence or hardware timing is claimed.
"""
import json
import os
import pathlib
import subprocess
import sys
from pymavlink.dialects.v20 import ardupilotmega as m

root=pathlib.Path(sys.argv[1]).resolve()
out=pathlib.Path(sys.argv[2]).resolve();out.mkdir(parents=True,exist_ok=True)
inc=root/"libraries/GCS_MAVLink/include/mavlink/v1.0"
sensor=root/"libraries/AP_InertialSensor"
gcs=(root/"ArduCopter/GCS_Mavlink.pde").read_text()
assert "if (!ap.initialised && !motors.armed()) {\n        system_status = MAV_STATE_BOOT;\n    }" in gcs
start=gcs.index("        case MAV_CMD_PREFLIGHT_CALIBRATION:")
end=gcs.index("        case MAV_CMD_COMPONENT_ARM_DISARM:",start)
(out/"calibration_cases.inc").write_text(gcs[start:end])
start=gcs.index("    // Delay callbacks must not arm")
end=gcs.index("    uint8_t result",start)
(out/"dispatch_guard.inc").write_text(gcs[start:end])
(out/"AP_Progmem.h").write_text('#pragma once\ntypedef char prog_char; typedef char prog_char_t;\n#define PSTR(x) (x)\n')
(out/"AP_HAL.h").write_text(r'''
#pragma once
#include <stdint.h>
#include <stddef.h>
#include <cstring>
#include <cstdarg>
#include <cstdio>
#include "AP_Progmem.h"
namespace AP_HAL {
struct Scheduler { uint32_t millis(); void delay(uint16_t); };
struct Console { void println_P(const char*); };
struct Util { void vsnprintf_P(char *p,size_t n,const char *fmt,va_list a) { vsnprintf(p,n,fmt,a); } };
struct HAL { Scheduler *scheduler; Console *console; Util *util; };
}
''')
(out/"GCS_MAVLink.h").write_text(r'''
#pragma once
#include <stdint.h>
#include <stddef.h>
#define MAVLINK_SEPARATE_HELPERS
#define MAVLINK_USE_CONVENIENCE_FUNCTIONS
#define MAVLINK_MAX_PAYLOAD_LEN 104
#define MAVLINK_COMM_NUM_BUFFERS 2
#include "mavlink_types.h"
extern mavlink_system_t mavlink_system;
void comm_send_ch(mavlink_channel_t,uint8_t);
uint16_t comm_get_txspace(mavlink_channel_t);
uint16_t comm_get_available(mavlink_channel_t);
uint8_t comm_receive_ch(mavlink_channel_t);
#include "ardupilotmega/mavlink.h"
#define SEVERITY_USER_RESPONSE 5
''')
template=pathlib.Path(__file__).with_name("rc12")/"calibration_host.cpp"
frames=[m.MAVLink_command_long_message(0,0,42429,0,i,0,0,0,0,0,0).pack(
    m.MAVLink(None,srcSystem=255,srcComponent=190)) for i in range(1,7)]
assert len(set(map(len,frames)))==1
(out/"poses.inc").write_text("static const uint8_t poses[6][%d]={%s};\n" %
    (len(frames[0]),",".join("{"+",".join(map(str,f))+"}" for f in frames)))
(out/"calibration_host.cpp").write_bytes(template.read_bytes())
exe=out/"calibration-host"
cmd=["c++","-std=c++11","-O1","-g","-fsanitize=address,undefined","-fno-omit-frame-pointer",
     "-I",str(out),"-I",str(inc),"-I",str(root/"libraries/GCS_MAVLink"),"-I",str(sensor),
     str(out/"calibration_host.cpp"),"-o",str(exe)]
subprocess.run(cmd,check=True)
result=subprocess.run([str(exe)],text=True,capture_output=True,
    env={**os.environ,"ASAN_OPTIONS":"detect_leaks=0"})
if result.returncode:
    print(result.stderr,file=sys.stderr)
    result.check_returncode()
print(result.stdout,end="")
(out/"result.json").write_text(result.stdout)
json.loads(result.stdout)
