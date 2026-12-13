# RC11 Full — functional audit and candidate gates

Date: 2026-12-13. Scope: ArduCopter 3.2.1, ATmega2560, APM2 QUAD, MS5607.
Status: ReNova 1.0 software candidate; physical validation pending.
Mandatory baseline: [RC10-functional-audit.md](RC10-functional-audit.md), unchanged.
Parent integration commit: `4329055`, branch `fix/rc7-gps-parameters`.
Working branch: `work/renova-1.0-rc11-audit`. Main is not a deployment target.

## Findings and changes

| RC10/upstream finding | RC11 treatment | Evidence boundary |
|---|---|---|
| Calibration loop could wait indefinitely with no arriving byte, despite its outer 30 s deadline | Continuously checked deadline; cooperative RX through Copter's existing callback | Actual adapter with fake clock/UART; silent/busy links, rollover and stalled TX |
| Current Mission Planner sends ACCELCAL_VEHICLE_POS (42429), whereas old code waited for any COMMAND_ACK | Six expected positions, requests repeated each second; sender/link/position/target checks; historical ACK retained | Independent pymavlink frames through actual parser and adapter; real UI/IMU pending |
| Six-position routine returned ACCEPTED when solver returned false | FAILED on false; save trim only on success | Actual extracted GCS branch with injected solver outcome, not physical convergence |
| Gyro command ignored calibration failure | Check gyro_calibrated_ok_all | Actual GCS branch with injected state |
| Barometer/radio trim could acknowledge absent input | Reject unhealthy barometer and missing/failed RC receiver | Synthetic health/receiver state |
| Delay callbacks could process unrelated commands during calibration | Guard sessions; route pose responses and heartbeat; ignore other operations until completion | All 256 message IDs at actual extracted dispatch guard |
| Incoming MAVLink2 heartbeat discarded | Accept unsigned CRC-valid ID 0; retain SYSID_MYGCS check and original failsafe handler | Parser tests and unchanged handler; physical failsafe pending |
| v2 telemetry can make Mission Planner send operations outside RC10's allowlist | RENOVA_USB_V2 at unused key 119; default 1 preserves RC10, 0 emits v1 | Real TX helper in both profiles; 186 existing enum IDs unchanged; format remains 120 |
| Radio/compass settings absent from v2 writes | Bounded settings and disarmed compass offsets | Wire/range tests; persistence pending |
| Calibration text buffer left bytes uninitialised after NUL; empty text accessed before buffer | Zero all 50 bytes; check length; limit TX wait to 1 s | Actual formatter under AddressSanitizer/UBSan |
| Two serial consumers would otherwise parse calibration input | Existing GCS callback owns RX | Removes adapter's extra packet buffer; peak stack remains unknown |

Mission Planner source inspected: commit `261271928a78a9e91395ee9e380151dce4c34e73`, files `GCSViews/ConfigurationView/ConfigAccelerometerCalibration.cs` and `ExtLibs/ArduPilot/Mavlink/MAVLinkInterface.cs`. This is source interoperability evidence, not execution of Mission Planner. Its six-position UI returns from doCommand immediately and then subscribes to prompts; periodic prompt transmission covers that subscription race.

## Retention inventory

The audit checks 1,823 tracked upstream files: 11 intentionally modified, 1,812 retaining their bytes. Generated headers are additionally archived. Hash equality proves unchanged content, not the correctness of every upstream function.

Actual AVR macros and linked symbols are archived. Several static flight-mode/failsafe functions are inlined; their source, compile conditions and linked callers are checked rather than treating missing individual symbols as removal.

| Subsystem | Software evidence | Physical gate |
|---|---|---|
| Bootloader/reset | HEX checksum, EOF and address checks below 253952; no bootloader changed | Upload/verify twice; cold/warm restart cycles |
| Parameters/EEPROM | AP_Param unchanged; 186 old keys unchanged; new key 119 only | Configuration export/readback, power-cycle and rollback |
| GPS | u-blox linked; saved values retained; fresh default 2; writes 1/2 retained | Cold/warm fix, satellites, HDOP, stationary drift |
| IMU/attitude | Original MPU6000/DCM/INAV paths; synthetic trim sign tests | Axis signs, drift, scale/offsets, prearm checks |
| Level | RC10 32 samples, acceleration 9.3–10.3 m/s², gyro norm <0.05 rad/s, ±10° limit | Reference plane, motion/tilt rejection, persistence |
| Barometer | RC10 MS5607 arithmetic retained, independent host reference | Confirm sensor; pressure/temperature/altitude against reference |
| Battery | Disabled default unchanged; RC9 enable writes and RC6 independent scheduling | Meter/load reference, capacity, failsafe |
| RC/motors | Original input/output and QUAD mixer unchanged | Mapping/endpoints/reversal; receiver loss; isolated actuators |
| Camera/mount | Enabled macros; trigger_pic and update_mount_position linked | Trigger/gimbal hardware |
| DataFlash | Logging enabled, DataFlash_APM2 and download handlers linked | Chip health, write/read/download |
| Arming and radio/battery/GCS/GPS/estimator/main-loop protections | Original safety files/defaults unchanged; linked callers; added calibration guard | Controlled fault injection/recovery with safety checks intact |
| Modes/missions/navigation | Original source, set_mode and AP_Mission linked; v1 route retained | Bench transitions/storage; separate flight program later |
| Autotune/PosHold/fence/sonar | Enabled in compiler output; original implementations | Sensor/functional tests, then separate flight validation |
| HAL/scheduler/serial/SPI/I²C | Original implementations unchanged | Bus load/faults, supply integrity, sustained operation |
| MAVLink | Mixed versions, channel isolation, CRC/truncation, timeout/rollover and unsupported-frame tests | Real Mission Planner sessions and packet-rate logs |

Original APM2 exclusions remain: CLI, rally, parachute, FrSky telemetry, optical flow, sprayer, EPM and terrain. AVR uses one IMU instance and a 100 Hz loop. “Full” means that original APM2 build configuration, not every feature in the ArduPilot source tree.

RC4 raw-ADC diagnostic text was already absent from RC10. It is not claimed restored. The separate ADC diagnostic remains available; it is not a flight image. No RC9/10 feature was removed to save memory.

## Resources and limits

Final measured values: [RC11-results.json](../evidence/RC11-results.json).
Flash = .text + .data. Static SRAM = .data + .bss + .noinit. The 253952-byte application budget reserves 8 KiB of Flash; actual bootloader/fuses remain a physical check.

The SRAM remainder must cover heap, stack and interrupt nesting. Emulator startup Free RAM is not a peak under load. Compiler .su files are frame estimates, not full call chains or interrupt maxima. No physical stack watermark or loop-latency result is claimed.

The 104-byte global MAVLink buffer is unchanged. V2 RX stores at most 33 bytes in existing payload storage. Partial-frame recovery remains 250 ms, tested across time rollover. Pose waits are bounded at 30 s each under a functioning scheduler/callback; text TX waits at 1 s.

These deadlines do not bound a dead IMU backend: original wait_for_sample may wait indefinitely for sensor samples. This is an open safety gate. The unchanged six-point solver and gyro algorithm are not certified by injected return values. Individually bounded RC endpoints still need cross-parameter consistency and prearm checks.

## Candidate decision

Required software gates: successful build/link; Flash/SRAM budget; HEX integrity; old parameter IDs and feature retention; prior relevant regressions; parser/calibration sanitizer tests; clean rebuild comparison; archived source/toolchain/provenance.

All physical gates remain pending without evidence for the exact RC11 HEX. RC9 operator reports of 10/10 starts, GPS fix and battery display remain historical reports, not RC11 measurements.

No stable 1.0 tag, release, main-branch merge or flight-readiness declaration is authorized by these software results.
