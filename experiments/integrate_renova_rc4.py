#!/usr/bin/env python3
"""RC4 bench instrumentation: observe existing battery ADC path, do not change its behavior."""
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

patch("libraries/AP_BattMonitor/AP_BattMonitor.h",
      "    float voltage() const { return _voltage; }",
      """    float voltage() const { return _voltage; }
    // Diagnostic accessors only; read_latest does not reset the average.
    int8_t renova_volt_pin() const { return _volt_pin; }
    float renova_multiplier() const { return _volt_multiplier; }
    float renova_pin_voltage() const { return _renova_pin_voltage; }
    float renova_raw() const { return _volt_pin_analog_source ?
        _volt_pin_analog_source->read_latest() : -1.0f; }""")
patch("libraries/AP_BattMonitor/AP_BattMonitor.h",
      "    float       _voltage;                   /// last read voltage",
      """    float       _renova_pin_voltage;        // last voltage used in existing calculation
    float       _voltage;                   /// last read voltage""")
patch("libraries/AP_BattMonitor/AP_BattMonitor.cpp",
      "AP_BattMonitor::AP_BattMonitor(void) :\n    _voltage(0)",
      "AP_BattMonitor::AP_BattMonitor(void) :\n    _renova_pin_voltage(0), _voltage(0)")
patch("libraries/AP_BattMonitor/AP_BattMonitor.cpp",
      "_voltage = _volt_pin_analog_source->voltage_average() * _volt_multiplier;",
      """_renova_pin_voltage = _volt_pin_analog_source->voltage_average();
        _voltage = _renova_pin_voltage * _volt_multiplier;""")
patch("ArduCopter/GCS_Mavlink.pde",
      "        0, 0, 0, 0);\n\n}\n\nstatic void NOINLINE send_location",
      """        0, 0, 0, 0);

    // Optional, rate-limited bench observation. No extra ADC conversions,
    // no writes to parameters, no changes to the existing battery/failsafe logic.
    static uint32_t renova_batt_last;
    if (chan == MAVLINK_COMM_0 && !motors.armed() &&
        (uint32_t)(millis()-renova_batt_last) >= 5000U &&
        comm_get_txspace(chan) >= MAVLINK_MSG_ID_STATUSTEXT_LEN+12) {
        renova_batt_last=millis();
        char msg[50]={0};
        hal.util->snprintf_P(msg,sizeof(msg),PSTR("ADC p%d r%d in%d m%d out%d"),
            (int)battery.renova_volt_pin(),(int)battery.renova_raw(),
            (int)constrain_float(battery.renova_pin_voltage()*1000,0,30000),
            (int)constrain_float(battery.renova_multiplier()*100,0,30000),
            (int)constrain_float(battery.voltage()*1000,0,30000));
        mavlink_msg_statustext_send(chan,6,msg);
    }
}

static void NOINLINE send_location""")
patch("ArduCopter/ArduCopter.pde",
      '#define THISFIRMWARE "ArduCopter V3.2.1 ReNova RC3 MS5607"',
      '#define THISFIRMWARE "ArduCopter V3.2.1 ReNova RC4 ADC"')
print("RC4: observe raw ADC counts, sampled input mV, multiplier x100 and calculated battery mV; unchanged battery calculation.")
