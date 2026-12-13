#!/usr/bin/env python3
"""RC8 Full: receive USB telemetry stream requests on MAVLink2 (bench only)."""
import pathlib
import subprocess
import sys

here = pathlib.Path(__file__).resolve().parent
root = pathlib.Path(sys.argv[1])
subprocess.run([sys.executable, str(here / "integrate_renova_rc7_full.py"), str(root)], check=True)

def patch(path, old, new):
    p = root / path
    s = p.read_text()
    assert s.count(old) == 1, (path, old)
    p.write_text(s.replace(old, new))

base = "libraries/GCS_MAVLink/include/mavlink/v1.0/"
p = base + "renova_rx_probe.h"
patch(p, "if(b!=20 && b!=21 && b!=23)", "if(b!=20 && b!=21 && b!=23 && b!=66)")
patch(p, "s.id==20?214:(s.id==21?159:168)", "s.id==20?214:(s.id==21?159:(s.id==23?168:148))")
patch(p, "uint8_t n=s.id==20?20:(s.id==21?2:23);", "uint8_t n=s.id==20?20:(s.id==21?2:(s.id==23?23:6));")
patch(p, "    if(s.id==23) {", """    if(s.id==66) {
        // Only bounded telemetry requests; no mission or actuator commands.
        const uint16_t rate = (uint16_t)payload[0] | ((uint16_t)payload[1]<<8);
        const uint8_t stream = payload[4], start = payload[5];
        if (rate>10 || start>1) return 2;
        if (!(stream<=4 || stream==6 || stream==10 || stream==11 || stream==12)) return 2;
    }
    if(s.id==23) {""")
patch(base+"mavlink_helpers.h",
      "rxmsg->len = renova_rx.id == 20 ? 20 : (renova_rx.id == 21 ? 2 : 23);",
      "rxmsg->len = renova_rx.id == 20 ? 20 : (renova_rx.id == 21 ? 2 : (renova_rx.id == 23 ? 23 : 6));")
patch(base+"mavlink_helpers.h",
      "Only CRC-valid unsigned READ/LIST and scoped configuration SET messages are dispatched.",
      "CRC-valid unsigned READ/LIST, scoped SET and bounded telemetry requests.")
# Reuse the original target checks and nonpersistent stream-rate handler.
gcs = (root / "ArduCopter/GCS_Mavlink.pde").read_text()
assert "case MAVLINK_MSG_ID_REQUEST_DATA_STREAM:" in gcs
assert "handle_request_data_stream(msg, false);" in gcs
patch("ArduCopter/ArduCopter.pde", "ReNova RC7 Full", "ReNova RC8 Full")
print("RC8: MAVLink2 REQUEST_DATA_STREAM (66), 0-10 Hz, original nonpersistent handler; no new actuator/mission commands.")
