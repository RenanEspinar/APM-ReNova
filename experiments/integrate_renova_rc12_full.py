#!/usr/bin/env python3
"""RC12: distinguish startup refusal from calibration failure; preserve RC11."""
import pathlib
import subprocess
import sys

here = pathlib.Path(__file__).resolve().parent
root = pathlib.Path(sys.argv[1]).resolve()
subprocess.run([sys.executable, str(here / "integrate_renova_rc11_full.py"), str(root)], check=True)

def patch(path, old, new):
    p = root / path
    s = p.read_text()
    assert s.count(old) == 1, (path, old)
    p.write_text(s.replace(old, new))

p = "ArduCopter/GCS_Mavlink.pde"
# Do not advertise standby during startup. Preserve the original state once initialized.
patch(p, "    mavlink_msg_heartbeat_send(\n", """    if (!ap.initialised && !motors.armed()) {
        system_status = MAV_STATE_BOOT;
    }
    mavlink_msg_heartbeat_send(
""")
# Never queue a calibration for later or wait inside the startup callback.
patch(p, """            if (motors.armed() || in_mavlink_delay || !ap.initialised) {
                result = MAV_RESULT_FAILED;
                break;
            }
            RenovaCalibrationGuard calibration_guard;""", """            if (motors.armed()) {
                send_text_P(SEVERITY_HIGH, PSTR("Calibration denied: armed"));
                result = MAV_RESULT_FAILED;
                break;
            }
            if (in_mavlink_delay || !ap.initialised) {
                send_text_P(SEVERITY_HIGH, PSTR("Calibration: wait for startup, then retry"));
                result = MAV_RESULT_TEMPORARILY_REJECTED;
                break;
            }
            RenovaCalibrationGuard calibration_guard;""")
patch(p, """                    if (!ins.healthy() || !(mag>9.3f && mag<10.3f) ||
                        !(w.length()<0.05f)) {
                        healthy = false;
                        break;
                    }""", """                    if (!ins.healthy()) {
                        send_text_P(SEVERITY_HIGH, PSTR("Level failed: IMU unhealthy"));
                        healthy = false;
                        break;
                    }
                    if (!(mag>9.3f && mag<10.3f)) {
                        send_text_P(SEVERITY_HIGH, PSTR("Level failed: accel magnitude"));
                        healthy = false;
                        break;
                    }
                    if (!(w.length()<0.05f)) {
                        send_text_P(SEVERITY_HIGH, PSTR("Level failed: motion detected"));
                        healthy = false;
                        break;
                    }""")
patch(p, """                if (!(fabsf(r)<=radians(10.0f) && fabsf(p)<=radians(10.0f))) break;""", """                if (!(fabsf(r)<=radians(10.0f) && fabsf(p)<=radians(10.0f))) {
                    send_text_P(SEVERITY_HIGH, PSTR("Level failed: tilt exceeds limit"));
                    break;
                }""")
patch("ArduCopter/ArduCopter.pde", "ReNova RC11 Full", "ReNova RC12 Full")
print("RC12: explicit boot state and calibration refusal diagnostics; unchanged sensor limits and GPS.")
