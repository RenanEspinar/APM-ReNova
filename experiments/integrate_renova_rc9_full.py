#!/usr/bin/env python3
"""RC9 Full: allow enabling the existing analog battery monitor on the bench."""
import pathlib
import subprocess
import sys

here = pathlib.Path(__file__).resolve().parent
root = pathlib.Path(sys.argv[1])
subprocess.run([sys.executable, str(here / "integrate_renova_rc8_full.py"), str(root)], check=True)

def patch(path, old, new):
    p = root / path
    s = p.read_text()
    assert s.count(old) == 1, (path, old)
    p.write_text(s.replace(old, new))

patch("libraries/GCS_MAVLink/include/mavlink/v1.0/renova_rx_probe.h",
      "        bool allowed =\n",
      """        bool allowed =
            (RENOVA_KEY(name,"BATT_MONITOR") && (value==3.0f || value==4.0f)) ||
""")
patch("ArduCopter/ArduCopter.pde", "ReNova RC8 Full", "ReNova RC9 Full")
gcs = (root / "ArduCopter/GCS_Mavlink.pde").read_text()
assert "if (motors.armed()) break;\n        handle_param_set(msg, &DataFlash);" in gcs
# Preserve the upstream disabled default until the actual power module is verified.
assert 'AP_GROUPINFO("MONITOR", 0, AP_BattMonitor, _monitoring, AP_BATT_MONITOR_DISABLED),' in (root/"libraries/AP_BattMonitor/AP_BattMonitor.cpp").read_text()
print("RC9: analog voltage-only or voltage/current configuration via existing disarmed handler; no default or failsafe changes.")
