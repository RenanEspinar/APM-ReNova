# Physical bench observations — 2026-12-13
Operator: Renan Espinar Saavedra. APM 2.8 / ATmega2560, QUAD. Mission Planner 1.3.83 build 1.3.9384.38258.
Firmware RC12 build commit cc47656fb232d0fcedce7da8f103f41fd4f9f7ed; CI run 49110382493 passed all software gates. Firmware banner was observed; exact flashed HEX hash/readback has not been supplied for this session.
## Observations (operator-supplied screenshots and terminal output)
| ID | Firmware | Evidence | Outcome |
|---|---|---|---|
| B01 | RC11 as reported | Direct MAVLink1 command 241, param5=2, immediate after heartbeat | ACK 4, failed, twice; startup guard suspected, not isolated conclusively |
| B02 | RC11 as reported | Same connection held for 20 s before command | ACK 0, accepted; heartbeat state 3; raw accel (-59,67,-954) mg, gyro (1,0,0) mrad/s; attitude roll 0.001878049 rad, pitch -0.000548642 rad before command |
| B03 | RC12 banner visible | Mission Planner HUD: voltage 15.31 V; GPS 3D fix, 4 satellites, HDOP 3.8 | Telemetry displayed; voltage accuracy and GPS accuracy not independently established |
| B04 | RC12 banner visible | Frame Type X selected in Mission Planner | UI observation; EEPROM readback pending |
| B05 | RC12 banner visible | Six-position calibration UI displays Calibration successful | One successful observed calibration session; repeatability and EEPROM persistence pending |
| B06 | RC12 banner visible | Calibrate Level button displays Completed following B05 | One successful observed level-calibration session; independent angle reference and persistence pending |
## Evidence boundaries
These are operator bench observations, not controlled comparative trials. No flight, safety or navigation validation claimed. GPS location and map excluded from public repository for privacy. Original screenshots retained in conversation; this file is a textual record, not a substitute for raw logs. Record later tests in separate entries with firmware SHA, hardware details, timestamp, parameter dumps and raw evidence. Compass, radio, ESC, failsafes, repeatability, dynamic SRAM and baseline comparison remain pending.
