#!/usr/bin/env python3
"""RC5 Lite: modern battery display compatibility, bench-only USB telemetry."""
import pathlib
import subprocess
import sys

here=pathlib.Path(__file__).resolve().parent
root=pathlib.Path(sys.argv[1])
subprocess.run([sys.executable,str(here/"integrate_renova_rc3.py"),str(root)],check=True)
def patch(path,old,new):
    p=root/path
    s=p.read_text()
    assert s.count(old)==1,(path,old)
    p.write_text(s.replace(old,new))
base="libraries/GCS_MAVLink/include/mavlink/v1.0/"
# Modern BATTERY_STATUS has identical 36-byte base layout but CRC extra 154.
# Only update the TX convenience header, not the legacy RX table.
patch(base+"common/mavlink_msg_battery_status.h",
      "#define MAVLINK_MSG_ID_BATTERY_STATUS_CRC 42",
      "#define MAVLINK_MSG_ID_BATTERY_STATUS_CRC 154")
patch(base+"common/mavlink_msg_battery_status.h",
      "#define MAVLINK_MSG_ID_147_CRC 42",
      "#define MAVLINK_MSG_ID_147_CRC 154")
patch(base+"mavlink_helpers.h","msgid == 125 || msgid == 150",
      "msgid == 125 || msgid == 147 || msgid == 150")
patch("ArduCopter/GCS_Mavlink.pde",
      "        0, 0, 0, 0);\n\n}\n\nstatic void NOINLINE send_location",
      """        0, 0, 0, 0);

    // Bench USB only; keep SYS_STATUS and existing power status intact.
    // This module measures total pack voltage, not individual cell voltages.
    static uint32_t renova_last_batt;
    if (chan == MAVLINK_COMM_0 && !motors.armed() &&
        (uint32_t)(millis()-renova_last_batt) >= 1000U &&
        (battery.monitoring() == AP_BATT_MONITOR_VOLTAGE_ONLY ||
         battery.monitoring() == AP_BATT_MONITOR_VOLTAGE_AND_CURRENT) &&
        comm_get_txspace(chan) >= MAVLINK_MSG_ID_BATTERY_STATUS_LEN+12+
                                  MAVLINK_MSG_ID_POWER_STATUS_LEN+12) {
        renova_last_batt=millis();
        uint16_t volts[10];
        memset(volts,0xff,sizeof(volts));
        const float pack_mv=battery.voltage()*1000.0f;
        if (pack_mv>0.0f && pack_mv<65535.0f) volts[0]=(uint16_t)pack_mv;
        const float used=battery.current_total_mah();
        const int32_t mah=(battery.monitoring()==AP_BATT_MONITOR_VOLTAGE_AND_CURRENT &&
                           used>=0.0f && used<2000000000.0f)?(int32_t)used:-1;
        mavlink_msg_battery_status_send(chan,0,0,0,32767,volts,battery_current,
                                       mah,-1,battery_remaining);
    }
}

static void NOINLINE send_location""")
patch("ArduCopter/ArduCopter.pde",
      '#define THISFIRMWARE "ArduCopter V3.2.1 ReNova RC3 MS5607"',
      '#define THISFIRMWARE "ArduCopter V3.2.1 ReNova RC5 Lite"')
patch("ArduCopter/config.h","# define CAMERA        ENABLED","# define CAMERA        DISABLED")
patch("ArduCopter/config.h","# define MOUNT         ENABLED","# define MOUNT         DISABLED")
print("RC5 Lite: modern BATTERY_STATUS CRC154, total voltage only, disarmed USB, optional camera/gimbal excluded.")
