# RC11 protocol contract

Scope: APM2 QUAD/MS5607. A compatibility bridge, not full MAVLink2.

## Transport profiles

| Setting | USB transmission | Reception |
|---|---|---|
| RENOVA_USB_V2=1, default | Existing 27-ID v2 telemetry allowlist when room permits; legacy fallback/other messages retained | V1 plus scoped unsigned V2 below |
| RENOVA_USB_V2=0 | V1 for original configuration and mission workflows | V1 plus the same scoped V2 parser |
| Telemetry UART | Original V1 | Original V1 |

Change the selector while disarmed, save, close Mission Planner completely, reopen and reconnect. Check wire magic FE (v1) or FD (v2); the GCS can retain its previously detected protocol. EEPROM persistence remains a physical gate. No motor, failsafe, serial-speed or parameter-format settings change.

## Scoped v2 reception

| Message/command | Accepted content and handling |
|---|---|
| HEARTBEAT 0 | Base payload; original SYSID_MYGCS check and timestamp |
| PARAM_REQUEST_READ 20 / LIST 21 | Valid truncated/base payload; original handlers |
| PARAM_SET 23 | Exact keys/bounds below; original AP_Param handler; disarmed, outside calibration |
| REQUEST_DATA_STREAM 66 | 0–10 Hz, IDs 0–4/6/10–12, start 0/1; nonpersistent |
| COMMAND_LONG 76 / PREFLIGHT_CALIBRATION 241 | One operation: p1=1 gyro, p3=1 barometer, p4=1 radio trim, p5=1 six-point or p5=2 level; other fields zero; disarmed/initialized/health guards |
| COMMAND_LONG / ACCELCAL_VEHICLE_POS 42429 | p1 integer 1–6, others zero; active session, expected position/sender/component/link; target broadcast 0 or this vehicle/component |
| COMMAND_LONG / PREFLIGHT_SET_SENSOR_OFFSETS 242 | p1=2 or 5; p2–4 offsets ±4000, remaining zero; disarmed/initialized |

IDs above 255, incompatibility flags, signed frames, unknown operations and bad CRCs are rejected. Unsupported frames are consumed through their declared boundary; payload is not fed into legacy command dispatch. Inactivity recovery is 250 ms. Compatibility flags are ignored; incompatibility flags are rejected. Signing is absent; unsigned traffic is not authenticated.

Legacy v1 ACK forms remain: command=1/result=position and command=241/result=0. The latter cannot identify stale responses from a previous step. Prefer current pose handshake. Solver failure restores prior in-memory calibration through the original path; physical EEPROM confirmation remains necessary.

## Permitted v2 settings

| Key | Value |
|---|---|
| BATT_MONITOR | 3 or 4 |
| BATT_VOLT_PIN / BATT_CURR_PIN | 13 / 12 |
| BATT_VOLT_MULT | 1–30 |
| BATT_AMP_PERVOLT | 1–100 |
| BATT_AMP_OFFSET | 0–3.3 V |
| BATT_CAPACITY | 100–30000 mAh |
| GPS_TYPE | 1 or 2 |
| ARMING_CHECK | 1 only |
| RC1_…RC8_MIN/MAX/TRIM | Integer 800–2200 µs |
| RC1_…RC8_REV | −1 or +1 |
| RC1_…RC8_DZ | Integer 0–200 |
| COMPASS_LEARN / AUTODEC / EXTERNAL | 0 or 1 |
| COMPASS_USE | 1 only |
| COMPASS_DEC | ±3.141593 rad |
| COMPASS_ORIENT / AHRS_ORIENTATION | Integer 0–25 |
| COMPASS_OFS_X/Y/Z | ±4000, legacy offset units |
| RENOVA_USB_V2 | 0 or 1 |

NaN/Inf, suffix aliases and out-of-bound settings are rejected. AP_Param decides whether a named parameter actually exists. Other original parameters remain accessible through the legacy profile. No new v2 permission weakens arming/failsafe settings.

## Remaining gaps

Full v2 flight-control/mode/mission/RC-override handling, signing, extended parameters, FTP, command-int, arbitrary message intervals, modern onboard magnetometer calibration and simple accel calibration p5=4 are not implemented. Compass uses the original GCS-side workflow. No modern capability advertisement is fabricated.

Without zero truncation, v2 adds 4 bytes per frame: heartbeat 17→21, attitude 36→40. At 115200 baud, 8N1 theoretical line capacity is 11520 bytes/s before gaps; this is not measured throughput.

Primary sources: [v2 framing](https://mavlink.io/en/guide/mavlink_2.html), [command protocol](https://mavlink.io/en/services/command.html), [inspected Mission Planner UI](https://github.com/ArduPilot/MissionPlanner/blob/261271928a78a9e91395ee9e380151dce4c34e73/GCSViews/ConfigurationView/ConfigAccelerometerCalibration.cs).
