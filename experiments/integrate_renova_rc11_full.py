#!/usr/bin/env python3
"""RC11 Full bench candidate, applied to exact upstream through unchanged RC10."""
import pathlib
import subprocess
import sys

here = pathlib.Path(__file__).resolve().parent
root = pathlib.Path(sys.argv[1]).resolve()
subprocess.run([sys.executable, str(here / "integrate_renova_rc10_full.py"), str(root)], check=True)

def patch(path, old, new):
    p = root / path
    s = p.read_text()
    if s.count(old) != 1:
        raise RuntimeError(f"RC11 patch anchor mismatch: {path}: {old!r}")
    p.write_text(s.replace(old, new))

base = "libraries/GCS_MAVLink/include/mavlink/v1.0/"
(root / base / "renova_calibration.h").write_bytes((here / "rc11/renova_calibration.h").read_bytes())
p = base + "renova_rx_probe.h"
patch(p, "#include <stdint.h>", '#include <stdint.h>\n#include "renova_calibration.h"')
patch(p, "if(b!=20 && b!=21 && b!=23 && b!=66 && b!=76)",
      "if(b!=0 && b!=20 && b!=21 && b!=23 && b!=66 && b!=76)")
patch(p, "s.id==20?214:(s.id==21?159:(s.id==23?168:(s.id==66?148:152)))",
      "s.id==0?50:(s.id==20?214:(s.id==21?159:(s.id==23?168:(s.id==66?148:152))))")
patch(p, "uint8_t n=s.id==20?20:(s.id==21?2:(s.id==23?23:(s.id==66?6:33)));",
      "uint8_t n=s.id==0?9:(s.id==20?20:(s.id==21?2:(s.id==23?23:(s.id==66?6:33))));")
patch(p, """        // Only MAV_CMD_PREFLIGHT_CALIBRATION, param5=2 (level).
        // No other COMMAND_LONG operation is exposed over the new protocol.
        if(payload[28]!=241 || payload[29]!=0) return 2;
        for(uint8_t i=0;i<7;++i) {
            float v;
            memcpy(&v,payload+4*i,4);
            if(v!=(i==4?2.0f:0.0f)) return 2;
        }""", """        if (!renova_calibration_command(payload)) return 2;""")
# Keep every RC9/10 permitted setting and its bounds. Add radio endpoints and
# GCS-side compass calibration settings, not gain/failsafe/actuator controls.
patch(p, "        if (!allowed) return 2;", """        if (!allowed && name[0]=='R' && name[1]=='C' &&
            name[2]>='1' && name[2]<='8' && name[3]=='_') {
            allowed = ((RENOVA_KEY(name+4,"MIN") || RENOVA_KEY(name+4,"MAX") ||
                        RENOVA_KEY(name+4,"TRIM")) && value>=800 && value<=2200 &&
                        value==(int16_t)value) ||
                      (RENOVA_KEY(name+4,"REV") && (value==1 || value==-1)) ||
                      (RENOVA_KEY(name+4,"DZ") && value>=0 && value<=200 && value==(int16_t)value);
        }
        if (!allowed) {
            allowed = (RENOVA_KEY(name,"RENOVA_USB_V2") && (value==0 || value==1)) ||
                      ((RENOVA_KEY(name,"COMPASS_LEARN") || RENOVA_KEY(name,"COMPASS_AUTODEC") ||
                        RENOVA_KEY(name,"COMPASS_EXTERNAL")) && (value==0 || value==1)) ||
                      (RENOVA_KEY(name,"COMPASS_USE") && value==1) ||
                      (RENOVA_KEY(name,"COMPASS_DEC") && value>=-3.141593f && value<=3.141593f) ||
                      ((RENOVA_KEY(name,"COMPASS_ORIENT") || RENOVA_KEY(name,"AHRS_ORIENTATION")) &&
                       value>=0 && value<=25 && value==(int16_t)value) ||
                      ((RENOVA_KEY(name,"COMPASS_OFS_X") || RENOVA_KEY(name,"COMPASS_OFS_Y") ||
                        RENOVA_KEY(name,"COMPASS_OFS_Z")) && value>=-4000 && value<=4000);
        }
        if (!allowed) return 2;""")
patch(base+"mavlink_helpers.h",
      "rxmsg->len = renova_rx.id == 20 ? 20 : (renova_rx.id == 21 ? 2 : (renova_rx.id == 23 ? 23 : (renova_rx.id == 66 ? 6 : 33)));",
      "rxmsg->len = renova_rx.id == 0 ? 9 : (renova_rx.id == 20 ? 20 : (renova_rx.id == 21 ? 2 : (renova_rx.id == 23 ? 23 : (renova_rx.id == 66 ? 6 : 33))));")

# Explicit legacy profile for full original GCS configuration. Partial MAVLink2
# remains the RC10-compatible default. Add one previously unused EEPROM ID;
# never renumber existing keys or reset the format version.
patch("ArduCopter/Parameters.h", "        k_param_serial2_protocol,",
      "        k_param_serial2_protocol,\n        k_param_renova_usb_v2 = 119,")
patch("ArduCopter/Parameters.h", "    AP_Int16        format_version;",
      "    AP_Int8         renova_usb_v2;\n    AP_Int16        format_version;")
patch("ArduCopter/Parameters.pde", "    // @Param: SYSID_SW_MREV",
      """    // @Param: RENOVA_USB_V2
    // @DisplayName: ReNova USB experimental MAVLink2 telemetry
    // @Description: 1 retains the scoped RC10 protocol. 0 sends legacy MAVLink1 for full original setup. Restart the GCS after changing. No MAVLink2 signing or full control support is implied.
    // @Values: 0:Legacy MAVLink1,1:Scoped MAVLink2
    // @User: Advanced
    GSCALAR(renova_usb_v2, "RENOVA_USB_V2", 1),

    // @Param: SYSID_SW_MREV""")
patch(base+"mavlink_helpers.h", '#include "renova_tx_probe.h"',
      'extern bool renova_use_mavlink2();\n#include "renova_tx_probe.h"')
patch(base+"mavlink_helpers.h", "    if (chan == MAVLINK_COMM_0 && (msgid == 0 ||",
      "    if (chan == MAVLINK_COMM_0 && renova_use_mavlink2() && (msgid == 0 ||")

# The sensor solver, offsets, scale model and EEPROM layout remain upstream.
for name in ("AP_InertialSensor_UserInteract_MAVLink.h", "AP_InertialSensor_UserInteract_MAVLink.cpp"):
    (root / "libraries/AP_InertialSensor" / name).write_bytes((here / "rc11" / name).read_bytes())
p = "ArduCopter/GCS_Mavlink.pde"
patch(p, "static bool in_mavlink_delay;", """static bool in_mavlink_delay;
bool renova_use_mavlink2() { return g.renova_usb_v2.get()==1; }
static bool renova_calibrating;
class RenovaCalibrationGuard {
public:
    RenovaCalibrationGuard() { renova_calibrating=true; }
    ~RenovaCalibrationGuard() { renova_calibrating=false; }
};""")
patch(p, "void GCS_MAVLINK::handleMessage(mavlink_message_t* msg)\n{",
      """void GCS_MAVLINK::handleMessage(mavlink_message_t* msg)
{
    // Delay callbacks must not arm, write parameters or start another operation
    // while calibration temporarily changes INS state. Heartbeat tracking stays.
    if (renova_calibrating) {
        AP_InertialSensor_UserInteract_MAVLink::handle_message(chan, msg);
        if (msg->msgid != MAVLINK_MSG_ID_HEARTBEAT) return;
    }""")
patch(p, "        case MAV_CMD_PREFLIGHT_CALIBRATION:\n", "        case MAV_CMD_PREFLIGHT_CALIBRATION: {\n")
patch(p, "            if (packet.param5 == 2.0f) {", """            RenovaCalibrationGuard calibration_guard;
            if (packet.param5 == 2.0f) {""")
patch(p, "                AP_InertialSensor_UserInteract_MAVLink interact(chan);",
      "                AP_InertialSensor_UserInteract_MAVLink interact(chan, msg->sysid, msg->compid);")
patch(p, """                    ahrs.set_trim(Vector3f(trim_roll, trim_pitch, 0));
                }
                result = MAV_RESULT_ACCEPTED;""", """                    ahrs.set_trim(Vector3f(trim_roll, trim_pitch, 0));
                    result = MAV_RESULT_ACCEPTED;
                } else {
                    result = MAV_RESULT_FAILED;
                }""")
patch(p, """            break;

        case MAV_CMD_PREFLIGHT_SET_SENSOR_OFFSETS:
""", """            break;
        }

        case MAV_CMD_PREFLIGHT_SET_SENSOR_OFFSETS:
            if (motors.armed() || in_mavlink_delay || !ap.initialised) break;
""")
# Reject false gyro-success acknowledgements; don't alter the upstream solver.
patch(p, """                ahrs.reset_gyro_drift();
                result = MAV_RESULT_ACCEPTED;""", """                ahrs.reset_gyro_drift();
                result = ins.gyro_calibrated_ok_all() ? MAV_RESULT_ACCEPTED : MAV_RESULT_FAILED;""")
patch(p, """                init_barometer(false);                      // fast barometer calibration
                result = MAV_RESULT_ACCEPTED;""", """                if (!barometer.healthy()) break;
                init_barometer(false);                      // fast barometer calibration
                result = barometer.healthy() ? MAV_RESULT_ACCEPTED : MAV_RESULT_FAILED;""")
patch(p, """            if (packet.param4 == 1) {
                trim_radio();""", """            if (packet.param4 == 1) {
                if (!ap.rc_receiver_present || failsafe.radio) break;
                trim_radio();""")
patch("ArduCopter/ArduCopter.pde", "ReNova RC10 Full", "ReNova RC11 Full")
print("RC11: bounded six-position bridge, honest calibration results, heartbeat RX, scoped setup writes; bench only.")
