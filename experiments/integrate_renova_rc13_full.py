#!/usr/bin/env python3
"""RC13: expose the actual fixed CH5 selector and accept bounded mode setup."""
import pathlib
import subprocess
import sys

here = pathlib.Path(__file__).resolve().parent
root = pathlib.Path(sys.argv[1]).resolve()
subprocess.run([sys.executable, str(here / "integrate_renova_rc12_full.py"), str(root)], check=True)

def patch(path, old, new):
    p = root / path
    s = p.read_text()
    assert s.count(old) == 1, (path, old)
    p.write_text(s.replace(old, new))

# Add a new unused parameter key without renumbering or changing EEPROM version.
# The actual switch remains g.rc_5.radio_in; this is a read-only GCS descriptor.
patch("ArduCopter/Parameters.h", "        k_param_simple_modes,",
      "        k_param_simple_modes,\n        k_param_renova_fltmode_ch = 207,")
patch("ArduCopter/Parameters.h", "    AP_Int8         flight_mode1;",
      "    AP_Int8         renova_fltmode_ch;\n    AP_Int8         flight_mode1;")
patch("ArduCopter/Parameters.pde", "    // @Param: FLTMODE1",
      """    // @Param: FLTMODE_CH
    // @DisplayName: Fixed flight mode channel
    // @Description: Read-only descriptor for modern GCS. ArduCopter 3.2.1 reads RC5.
    // @ReadOnly: True
    // @Values: 5:Channel 5
    // @User: Advanced
    GSCALAR(renova_fltmode_ch, "FLTMODE_CH", 5),

    // @Param: FLTMODE1""")
patch("ArduCopter/Parameters.pde", '        cliSerial->printf_P(PSTR("load_all took %luus\\n"), micros() - before);\n    }\n}',
      '        cliSerial->printf_P(PSTR("load_all took %luus\\n"), micros() - before);\n    }\n    g.renova_fltmode_ch.set(5); // RAM only; never trust a stale EEPROM value.\n}')
# Reject attempts to alter the descriptor over either protocol. Preserve the
# prior disarmed parameter guard and ordinary AP_Param implementation.
patch("libraries/GCS_MAVLink/GCS_Common.cpp", "    // find the requested parameter\n    vp = AP_Param::find(key, &var_type);",
      """    if (strcmp_P(key, PSTR("FLTMODE_CH")) == 0) return;
    // find the requested parameter
    vp = AP_Param::find(key, &var_type);""")
# Mission Planner Save Modes writes FLTMODE1..6 and both simple-mode masks.
# Only documented, compiled-in Copter modes are accepted via scoped v2.
# No new mode-switch, arming, mission or actuator commands.
p = "libraries/GCS_MAVLink/include/mavlink/v1.0/renova_rx_probe.h"
patch(p, "        if (!allowed) return 2;", """        if (!allowed && name[0]=='F' && name[1]=='L' && name[2]=='T' &&
            name[3]=='M' && name[4]=='O' && name[5]=='D' && name[6]=='E' &&
            name[7]>='1' && name[7]<='6' && name[8]==0) {
            allowed = value==0 || value==1 || value==2 || value==3 ||
                      value==4 || value==5 || value==6 || value==7 ||
                      value==9 || value==11 || value==13 || value==16;
        }
        if (!allowed && (RENOVA_KEY(name,"SIMPLE") || RENOVA_KEY(name,"SUPER_SIMPLE"))) {
            allowed = value>=0 && value<=63 && value==(uint8_t)value;
        }
        if (!allowed) return 2;""")
assert "g.rc_5.radio_in" in (root/"ArduCopter/switches.pde").read_text()
patch("ArduCopter/ArduCopter.pde", "ReNova RC12 Full", "ReNova RC13 Full")
print("RC13: fixed read-only CH5 descriptor; bounded disarmed mode settings; original switch logic unchanged.")
