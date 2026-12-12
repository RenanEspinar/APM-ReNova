#!/usr/bin/env python3
"""v0.3 bench-only read-only RX with bounded recovery and expanded TX."""
import pathlib
import subprocess
import sys

here=pathlib.Path(__file__).resolve().parent
root=pathlib.Path(sys.argv[1])
subprocess.run([sys.executable,str(here/"integrate_mavlink2_rx.py"),str(root)],check=True)
p=root/"libraries/GCS_MAVLink/include/mavlink/v1.0/mavlink_helpers.h"
s=p.read_text()
def replace(a,b):
    global s
    assert s.count(a)==1,a
    s=s.replace(a,b)
# Read-only telemetry. Retain the existing v1 path when TX room is short.
replace("(msgid == 0 || msgid == 30 || msgid == 22)",
        "(msgid == 0 || msgid == 1 || msgid == 2 || msgid == 22 || msgid == 24 || msgid == 30 || msgid == 33 || msgid == 74 || msgid == 152)")
replace("    static RenovaRx renova_rx;\n    if (chan == MAVLINK_COMM_0) {", """    static RenovaRx renova_rx;
    static uint32_t renova_last_byte_ms;
    if (chan == MAVLINK_COMM_0) {
        const uint32_t now = renova_now_ms();
        // A partial MAVLink2 frame must not hold the parser indefinitely.
        // Unsigned subtraction handles the millisecond counter rollover.
        if (renova_rx.remaining &&
            status->parse_state > MAVLINK_PARSE_STATE_IDLE &&
            (uint32_t)(now - renova_last_byte_ms) >= 250U) {
            renova_rx.remaining = 0;
            status->parse_state = MAVLINK_PARSE_STATE_IDLE;
        }
        if (renova_rx.remaining || c == 0xfd) renova_last_byte_ms = now;""")
p.write_text(s)
p=root/"libraries/GCS_MAVLink/GCS_MAVLink.cpp"
s=p.read_text()
anchor='#include "include/mavlink/v1.0/mavlink_helpers.h"'
assert s.count(anchor)==1
s=s.replace(anchor,'''extern const AP_HAL::HAL& hal;
static uint32_t renova_now_ms() { return hal.scheduler->millis(); }
'''+anchor)
p.write_text(s)
print("v0.3: partial frame recovery after 250 ms inactivity, 9 TX message types, unchanged read-only RX allowlist.")
