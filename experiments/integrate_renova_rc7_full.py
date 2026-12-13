#!/usr/bin/env python3
"""RC7 full bench candidate: restore full features and add scoped GPS configuration."""
import pathlib
import subprocess
import sys

here = pathlib.Path(__file__).resolve().parent
root = pathlib.Path(sys.argv[1])
config = root / "ArduCopter/config.h"
original_config = config.read_text()
subprocess.run([sys.executable, str(here / "integrate_renova_rc6_lite.py"), str(root)], check=True)

def patch(path, old, new):
    p = root / path
    s = p.read_text()
    assert s.count(old) == 1, (path, old)
    p.write_text(s.replace(old, new))

# Undo only the two Lite feature exclusions; fail if other config changes appear.
expected = original_config.replace("# define CAMERA        ENABLED", "# define CAMERA        DISABLED").replace("# define MOUNT         ENABLED", "# define MOUNT         DISABLED")
assert config.read_text() == expected
config.write_text(original_config)

# Fresh EEPROM uses u-blox, while AP_Param still loads any previously saved value.
patch("libraries/AP_GPS/AP_GPS.cpp",
      'AP_GROUPINFO("TYPE",    0, AP_GPS, _type[0], 1),',
      'AP_GROUPINFO("TYPE",    0, AP_GPS, _type[0], 2),')

# Extend RC3's existing validated USB-only MAVLink2 PARAM_SET allowlist.
# Retain the disarmed check at the GCS handler, the legacy AP_Param
# persistence path, CRC checks, and rejection of unrelated controls.
patch("libraries/GCS_MAVLink/include/mavlink/v1.0/renova_rx_probe.h",
      "        bool allowed =\n",
      """        bool allowed =
            (RENOVA_KEY(name,"GPS_TYPE") && (value==1.0f || value==2.0f)) ||
            (RENOVA_KEY(name,"ARMING_CHECK") && value==1.0f) ||
""")
patch("libraries/GCS_MAVLink/include/mavlink/v1.0/renova_rx_probe.h",
      "// Only exact battery configuration keys. No arming, failsafe or flight controls.",
      "// Exact battery/GPS keys and enabling all arming checks only.")
patch("libraries/GCS_MAVLink/include/mavlink/v1.0/mavlink_helpers.h",
      "Only CRC-valid unsigned parameter READ/LIST and scoped battery SET messages are dispatched.",
      "Only CRC-valid unsigned READ/LIST and scoped configuration SET messages are dispatched.")
patch("ArduCopter/ArduCopter.pde", "ReNova RC6 Lite", "ReNova RC7 Full")
gcs = (root / "ArduCopter/GCS_Mavlink.pde").read_text()
assert "if (motors.armed()) break;\n        handle_param_set(msg, &DataFlash);" in gcs
print("RC7 Full: original camera/mount config, u-blox default, scoped USB parameter writes; disarmed bench only.")
