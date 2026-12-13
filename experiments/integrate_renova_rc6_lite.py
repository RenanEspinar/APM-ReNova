#!/usr/bin/env python3
"""RC6 Lite: independently schedule read-only battery telemetry during bench operation."""
import pathlib
import subprocess
import sys

here=pathlib.Path(__file__).resolve().parent
root=pathlib.Path(sys.argv[1])
subprocess.run([sys.executable,str(here/"integrate_renova_rc5_lite.py"),str(root)],check=True)
p=root/"ArduCopter/GCS_Mavlink.pde"
s=p.read_text()
start=s.index("    // Bench USB only; keep SYS_STATUS")
end=s.index("\n}\n\nstatic void NOINLINE send_location",start)
old=s[start:end]
assert old.count("mavlink_msg_battery_status_send")==1
# Place the separate sender outside SYS_STATUS. Retry on subsequent stream calls
# if the UART has insufficient room; never block or grow the TX buffer.
new="""}

// Independent read-only bench telemetry, not part of SYS_STATUS/POWER_STATUS burst.
static void NOINLINE renova_send_battery_status(mavlink_channel_t chan)
{
    static uint32_t last_sent;
    if (chan != MAVLINK_COMM_0 || !ap.initialised || motors.armed() ||
        (uint32_t)(millis()-last_sent) < 1000U ||
        comm_get_txspace(chan) < MAVLINK_MSG_ID_BATTERY_STATUS_LEN+12) {
        return;
    }
    const bool have_current = battery.monitoring()==AP_BATT_MONITOR_VOLTAGE_AND_CURRENT;
    if (!have_current && battery.monitoring()!=AP_BATT_MONITOR_VOLTAGE_ONLY) return;
    uint16_t volts[10];
    memset(volts,0xff,sizeof(volts));
    const float pack_mv=battery.voltage()*1000.0f;
    if (pack_mv>0.0f && pack_mv<65535.0f) volts[0]=(uint16_t)pack_mv;
    const float used=battery.current_total_mah();
    const int32_t mah=(have_current && used>=0.0f && used<2000000000.0f)?(int32_t)used:-1;
    const float ca=battery.current_amps()*100.0f;
    const int16_t current=(have_current && ca>=0.0f && ca<=32767.0f)?(int16_t)ca:-1;
    const int8_t remaining=have_current ? battery.capacity_remaining_pct() : -1;
    mavlink_msg_battery_status_send(chan,0,0,0,32767,volts,current,mah,-1,remaining);
    last_sent=millis();"""
s=s[:start]+new+s[end:]
old="""    if (stream_trigger(STREAM_RAW_SENSORS)) {
        send_message(MSG_RAW_IMU1);"""
assert s.count(old)==1
s=s.replace(old,"""    // Give the small battery message its own opportunity before telemetry bursts.
    // Existing parameter transfer and delay-callback guards above still apply.
    if (!telemetry_delayed(chan)) {
        renova_send_battery_status(chan);
    }

"""+old)
p.write_text(s)
p=root/"ArduCopter/ArduCopter.pde"
s=p.read_text()
assert s.count("ReNova RC5 Lite")==1
p.write_text(s.replace("ReNova RC5 Lite","ReNova RC6 Lite"))
print("RC6: BATTERY_STATUS scheduled independently, retry when TX room is unavailable, no larger buffers or changes to ADC/control.")
