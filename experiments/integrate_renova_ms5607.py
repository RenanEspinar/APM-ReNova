#!/usr/bin/env python3
"""MS5607-specific bench experiment on top of RC1; not a flight release."""
import pathlib
import subprocess
import sys

here=pathlib.Path(__file__).resolve().parent
root=pathlib.Path(sys.argv[1])
subprocess.run([sys.executable,str(here/"integrate_renova_rc1.py"),str(root)],check=True)
p=root/"libraries/AP_Baro/AP_Baro_MS5611.cpp"
s=p.read_text()
start=s.index("void AP_Baro_MS5611::_calculate()\n{")
end=s.index("\nfloat AP_Baro_MS5611::get_pressure()",start)
original=s[start:end]
# TE MS5607-02BA03 datasheet, pressure and temperature calculation and
# second-order compensation (pp. 8-9). Retain the upstream AVR float path.
# Explicit sensor-specific build, no autodetection and no EEPROM changes.
updated="""void AP_Baro_MS5611::_calculate()
{
#if CONFIG_HAL_BOARD == HAL_BOARD_APM2
    const float dT = D2 - (((uint32_t)C5) << 8);
    float TEMP = (dT * C6) / 8388608.0f;
    float OFF = C2 * 131072.0f + (C4 * dT) / 64.0f;
    float SENS = C1 * 65536.0f + (C3 * dT) / 128.0f;
    if (TEMP < 0.0f) {
        const float T2 = (dT * dT) / 2147483648.0f;
        const float aux = TEMP * TEMP;
        float OFF2 = 3.8125f * aux;
        float SENS2 = 2.0f * aux;
        if (TEMP < -3500.0f) {
            const float low = (TEMP + 3500.0f) * (TEMP + 3500.0f);
            OFF2 += 15.0f * low;
            SENS2 += 8.0f * low;
        }
        TEMP -= T2;
        OFF -= OFF2;
        SENS -= SENS2;
    }
    Press = (D1 * SENS / 2097152.0f - OFF) / 32768.0f;
    Temp = (TEMP + 2000.0f) * 0.01f;
#else
""" + original.split("{",1)[1].rsplit("}",1)[0] + """
#endif
}
"""
p.write_text(s[:start]+updated+s[end:])
p=root/"ArduCopter/ArduCopter.pde"
s=p.read_text()
old='#define THISFIRMWARE "ArduCopter V3.2.1 ReNova RC1"'
assert s.count(old)==1
p.write_text(s.replace(old,'#define THISFIRMWARE "ArduCopter V3.2.1 ReNova RC2 MS5607"'))
print("Applied MS5607-specific APM2 compensation; MS5611 builds require separate firmware.")
