# ReNova 1.0 — functional audit and regression gate
Date: 2026-12-13. Candidate RC10 Full, commit b09a12f2ad3f82bc3493e6aa7e3fa371f40a8689.
Status: experimental, bench only; not a flight release.

## Evidence
- RC10 CI: https://github.com/RenanEspinar/APM-ReNova/actions/runs/49073757459 — successful build, parser regressions, memory limits and bare MCU startup smoke check.
- RC9 bench observations reported by operator: 10/10 successful restarts, GPS 3D Fix, battery display 15.39 V, attitude telemetry. These are not yet independently reproduced or demonstrated on RC10.
- Prior ISP log reported by operator: 4096 EEPROM bytes verified after erase-pattern write, replacement bootloader 2374 bytes verified, RC7 Full 246638 flash bytes verified via USB. This does not establish every flash cell or all EEPROM patterns.
- RC10 linked Flash 247674 bytes / 253952 application budget (6278 bytes remaining); static SRAM 5642 / 8192 (2550 bytes before stack and heap). Bare MCU emulator reported 1950 bytes free at initialization; peak dynamic usage unknown.

## Required regression matrix
| Function | Source or software evidence | Physical release gate |
|---|---|---|
| USB bootloader and full image | HEX range checked by CI; prior RC7 verified | Flash/verify RC10 twice; no new bootloader intervention unless necessary |
| EEPROM / parameters | Original AP_Param handler; scoped v2 write parser | Read back and power-cycle; compare saved configuration |
| USB MAVLink 1 / partial MAVLink 2 | 2331 mixed protocol checks, 52 extra telemetry checks; CRC and timeout recovery | Repeated connect, 30-minute telemetry session, log packet rate and failures |
| Parameter enumeration | 27 synthetic sessions, 7488 synthetic entries | Enumerate actual parameters with Mission Planner; verify no missing keys |
| GPS u-blox | Default 2 on fresh EEPROM; v2 writes allow 1/2 | RC10 cold/warm startup, 3D Fix, satellites, HDOP and stationary drift; confirm persisted type |
| Attitude and IMU | Original attitude path retained; telemetry stream requests supported | Confirm actual signed roll/pitch/yaw, axes and stationary drift |
| Level calibration | 3840 scoped command parser checks; 32-sample trim implementation with health/motion/angle checks | Level on reference plane, confirm success and persisted trim; reject motion and excessive tilt |
| Six-position accel calibration | Legacy routine retained; modern v2 command/position handshake NOT implemented | Complete six positions, verify scale/offset persistence and prearm checks |
| Gyro and compass calibration | Legacy code retained; modern GCS command compatibility not established | Confirm calibration, compass orientation and consistency |
| Barometer MS5607 | Host compensation tests; sensor-specific build | Verify sensor model, pressure against reference, altitude stability |
| Battery voltage/current | 72 battery decoder checks; 3584 monitor parser checks | Measure against calibrated meter; confirm current under controlled bench load, correct capacity |
| Battery monitor and GPS parameter writes | 8960 scoped configuration parser checks | Save permitted settings and verify after power cycle |
| Stream requests | 19968 bounded parser checks | Attitude, position, battery, status and RC streams observed at requested rates |
| RC inputs and outputs | Upstream features retained, modern control protocol not validated | Calibrate radio; verify receiver, channel mapping, output behavior with propellers removed |
| Camera and mount | RC7 restores upstream config excluded by Lite | Confirm build feature presence and functionality if hardware available; not yet tested |
| Logging and diagnostics | Legacy logging code retained | Verify onboard log read/write and retrieval; external DataFlash health unknown |
| Arming / failsafes | Scoped v2 writes allow enabling all arming checks only; no new v2 arm commands | Verify enabled checks and failsafe behavior with actuators isolated; no bypass |
| Modes, missions and navigation | Legacy code retained; modern command/mission handling not established | Separate safety review and controlled validation before any flight release |
| Boot stability | RC9 operator report 10/10 | Repeat on RC10 with same hardware and power conditions |
| Resource and timing margins | CI Flash and static SRAM limits; bare MCU smoke check | Measure peak SRAM/stack, loop latency and stability under realistic sensor and link load |

## Known non-equivalences / gaps
- RC4 ADC instrumentation (raw ADC and input voltage STATUSTEXT) is not in the RC10 integration chain: RC5 starts from RC3, not RC4. Battery display is retained through RC5/6 but the diagnostic instrumentation is not. Track separately and evaluate memory impact before restoring.
- RC10 accepts only the scoped MAVLink2 level command, not full calibration/arming/mission command support. Legacy protocol paths are not proof of full Mission Planner compatibility.
- Battery monitor defaults to disabled upstream; existing saved settings may survive firmware replacement. GPS default only applies when a saved value is absent.
- Static memory and host wire checks do not demonstrate real-time or flight safety. Level calibration does not replace six-position accelerometer calibration.
- No source audit alone proves all upstream functions are available; verify compile-time exclusions, linked symbols and actual hardware behavior.
- RC10 firmware not physically tested at audit time.

## Change policy
Retain RC9 and RC10 build artifacts, hashes, and source commits as reference points. Each candidate must run all prior relevant regression tests, remain within measured memory budget, document deliberate feature changes, and repeat physical tests for affected functions. Never label a function flight-validated from parser tests or a single screenshot. Record hardware revision, power supply, GPS, firmware hash, GCS version, test conditions and raw evidence. Do not erase configuration as a routine update step. Main branch remains untouched until review. Any unsupported feature or failed gate must remain explicit; no flight-ready release until safety and independent validation gates are completed.
