#!/usr/bin/env python3
"""RC3: MS5607 bench candidate, scoped MAVLink2 battery configuration."""
import pathlib
import subprocess
import sys

here=pathlib.Path(__file__).resolve().parent
root=pathlib.Path(sys.argv[1])
subprocess.run([sys.executable,str(here/"integrate_renova_ms5607.py"),str(root)],check=True)
base=root/"libraries/GCS_MAVLink/include/mavlink/v1.0"
p=base/"renova_rx_probe.h"
s=p.read_text()
def replace(a,b):
    global s
    assert s.count(a)==1,a
    s=s.replace(a,b)
replace("/* ReNova read-only MAVLink2 RX research probe; no flight command dispatch.","/* ReNova MAVLink2 battery configuration research probe; no flight command dispatch.")
replace("#include <string.h>", """#include <string.h>
#ifdef __AVR__
#include <avr/pgmspace.h>
#define RENOVA_KEY(name,key) (strncmp_P(name,reinterpret_cast<const char *>(PSTR(key)),16)==0)
#else
#define RENOVA_KEY(name,key) (strncmp(name,key,16)==0)
#endif""")
replace("if(!b || b>20)","if(!b || b>23)")
replace("if(b!=20 && b!=21)","if(b!=20 && b!=21 && b!=23)")
replace("if(s.valid && i<20)","if(s.valid && i<23)")
replace("s.id==20?214:159","s.id==20?214:(s.id==21?159:168)")
replace("uint8_t n=s.id==20?20:2;","uint8_t n=s.id==20?20:(s.id==21?2:23);")
replace("    memset(payload+s.len,0,n-s.len);\n    return 1;",'''    memset(payload+s.len,0,n-s.len);
    if(s.id==23) {
        // Only exact battery configuration keys. No arming, failsafe or flight controls.
        const char *name = reinterpret_cast<const char *>(payload+6);
        float value;
        memcpy(&value,payload,4);
        bool allowed =
            (RENOVA_KEY(name,"BATT_VOLT_PIN") && value==13.0f) ||
            (RENOVA_KEY(name,"BATT_CURR_PIN") && value==12.0f) ||
            (RENOVA_KEY(name,"BATT_VOLT_MULT") && value>=1.0f && value<=30.0f) ||
            (RENOVA_KEY(name,"BATT_AMP_PERVOLT") && value>=1.0f && value<=100.0f) ||
            (RENOVA_KEY(name,"BATT_AMP_OFFSET") && value>=0.0f && value<=3.3f) ||
            (RENOVA_KEY(name,"BATT_CAPACITY") && value>=100.0f && value<=30000.0f);
        if (!allowed) return 2;
    }
    return 1;''')
p.write_text(s)
p=base/"mavlink_helpers.h"
s=p.read_text()
replace("rxmsg->len = renova_rx.id == 20 ? 20 : 2;","rxmsg->len = renova_rx.id == 20 ? 20 : (renova_rx.id == 21 ? 2 : 23);")
replace("Only CRC-valid unsigned parameter READ/LIST messages are dispatched.","Only CRC-valid unsigned parameter READ/LIST and scoped battery SET messages are dispatched.")
p.write_text(s)
p=root/"ArduCopter/GCS_Mavlink.pde"
s=p.read_text()
replace("case MAVLINK_MSG_ID_PARAM_SET:     // 23\n    {\n        handle_param_set(msg, &DataFlash);","case MAVLINK_MSG_ID_PARAM_SET:     // 23\n    {\n        // Bench candidate: reject parameter writes while armed, including legacy traffic.\n        if (motors.armed()) break;\n        handle_param_set(msg, &DataFlash);")
p.write_text(s)
p=root/"ArduCopter/ArduCopter.pde"
s=p.read_text()
replace('#define THISFIRMWARE "ArduCopter V3.2.1 ReNova RC2 MS5607"','#define THISFIRMWARE "ArduCopter V3.2.1 ReNova RC3 MS5607"')
p.write_text(s)
print("RC3: MS5607 retained; USB MAVLink2 accepts scoped battery PARAM_SET; existing EEPROM handler reused when disarmed.")
