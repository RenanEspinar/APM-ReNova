#!/usr/bin/env python3
"""RC10 Full: disarmed bench-only level calibration, based on Copter 3.3 trim convention."""
import pathlib
import subprocess
import sys

here = pathlib.Path(__file__).resolve().parent
root = pathlib.Path(sys.argv[1])
subprocess.run([sys.executable, str(here / "integrate_renova_rc9_full.py"), str(root)], check=True)

def patch(path, old, new):
    p = root / path
    s = p.read_text()
    assert s.count(old) == 1, (path, old)
    p.write_text(s.replace(old, new))

base = "libraries/GCS_MAVLink/include/mavlink/v1.0/"
p = base + "renova_rx_probe.h"
patch(p, "if(!b || b>23)", "if(!b || b>33)")
patch(p, "if(b!=20 && b!=21 && b!=23 && b!=66)", "if(b!=20 && b!=21 && b!=23 && b!=66 && b!=76)")
patch(p, "if(s.valid && i<23)", "if(s.valid && i<33)")
patch(p, "s.id==20?214:(s.id==21?159:(s.id==23?168:148))",
      "s.id==20?214:(s.id==21?159:(s.id==23?168:(s.id==66?148:152)))")
patch(p, "uint8_t n=s.id==20?20:(s.id==21?2:(s.id==23?23:6));",
      "uint8_t n=s.id==20?20:(s.id==21?2:(s.id==23?23:(s.id==66?6:33)));")
patch(p, "    if(s.id==66) {", """    if(s.id==76) {
        // Only MAV_CMD_PREFLIGHT_CALIBRATION, param5=2 (level).
        // No other COMMAND_LONG operation is exposed over the new protocol.
        if(payload[28]!=241 || payload[29]!=0) return 2;
        for(uint8_t i=0;i<7;++i) {
            float v;
            memcpy(&v,payload+4*i,4);
            if(v!=(i==4?2.0f:0.0f)) return 2;
        }
    }
    if(s.id==66) {""")
patch(base+"mavlink_helpers.h",
      "rxmsg->len = renova_rx.id == 20 ? 20 : (renova_rx.id == 21 ? 2 : (renova_rx.id == 23 ? 23 : 6));",
      "rxmsg->len = renova_rx.id == 20 ? 20 : (renova_rx.id == 21 ? 2 : (renova_rx.id == 23 ? 23 : (renova_rx.id == 66 ? 6 : 33)));")
# ACK in the existing protocol is sufficient; use the established target check.
# Samples are already scaled and offset by the INS backend. Do not apply them twice.
# No gyro/accel offsets, scaling or flight controller gains are changed.
p = "ArduCopter/GCS_Mavlink.pde"
patch(p, "        case MAV_CMD_PREFLIGHT_CALIBRATION:\n            if (packet.param1 == 1) {",
      """        case MAV_CMD_PREFLIGHT_CALIBRATION:
            if (motors.armed() || in_mavlink_delay || !ap.initialised) {
                result = MAV_RESULT_FAILED;
                break;
            }
            if (packet.param5 == 2.0f) {
                result = MAV_RESULT_FAILED;
                if (packet.param1 != 0 || packet.param2 != 0 || packet.param3 != 0 ||
                    packet.param4 != 0 || packet.param6 != 0 || packet.param7 != 0) break;
                Vector3f avg;
                bool healthy = true;
                for (uint8_t i=0; i<32; i++) {
                    ins.update();
                    const Vector3f a = ins.get_accel();
                    const Vector3f w = ins.get_gyro();
                    const float mag = a.length();
                    if (!ins.healthy() || !(mag>9.3f && mag<10.3f) ||
                        !(w.length()<0.05f)) {
                        healthy = false;
                        break;
                    }
                    avg += a;
                }
                if (!healthy || motors.armed()) break;
                avg /= 32.0f;
                // Copter 3.3 calibrated gravity convention, radians.
                const float r = atan2f(-avg.y,-avg.z);
                const float p = atan2f(avg.x,sqrtf(avg.y*avg.y+avg.z*avg.z));
                if (!(fabsf(r)<=radians(10.0f) && fabsf(p)<=radians(10.0f))) break;
                ahrs.set_trim(Vector3f(r,p,0));
                result = MAV_RESULT_ACCEPTED;
                break;
            }
            if (packet.param1 == 1) {""")
patch("ArduCopter/ArduCopter.pde", "ReNova RC9 Full", "ReNova RC10 Full")
print("RC10: bounded level trim; no other MAVLink2 calibration commands enabled; six-position modern handshake pending.")
