# ReNova RC15 — preliminary bench and first-lift report

Date: 2026-12-13. Platform: APM 2.8 / ATmega2560, F450 Quad X, 2212 960 KV motors, 1045 propellers, reported 4S 1300 mAh battery. Test location: La Paz, Bolivia (approx. 3600 m elevation).

**Status: experimental, not flight-qualified. Do not use as a stable flight release.**

## Reproducible software evidence

- Tested firmware source commit: `0e960e579c961a7df7f75db2e12cf7d97d41bbe2`.
- [Successful CI run](https://github.com/RenanEspinar/APM-ReNova/actions/runs/49142306787).
- [Bench package](https://github.com/RenanEspinar/APM-ReNova/actions/runs/49142306787/artifacts/16687519852) and [software evidence](https://github.com/RenanEspinar/APM-ReNova/actions/runs/49142306787/artifacts/16688465980). CI artifacts are time-limited (reported expiration 2027-03-13).
- Operator reported avrdude write and readback verification of 252578 bytes following reflash.

## Operator-reported physical observations

These are preliminary observations, not independent or instrumented flight validation.

| Test | Observation | Limit |
|---|---|---|
| ESC and motor test | All four motors initially started at 7% test throttle | Not a thrust or electrical-load measurement |
| Motor remapping | RN_MOT_MAP=7; Motor Test sequence reported correct | Physical mapping checked by operator |
| Radio loss | Motors stopped on transmitter loss in ground test | In-flight LAND response unverified; intermittent receiver warning previously observed |
| Attitude | Operator reported functioning orientation and correction | No full closed-loop frequency-response measurement |
| Compass/GPS | Compass response reported; GPS 3D fix with few satellites | Navigation accuracy unverified |
| Initial flight attempt | Crash; four propellers lost and frame PCB cracked | Cause not established |
| Recovery | RC15 reflashed; sensor response reported restored | Does not establish impact damage is absent |
| Pitch bench snapshot | Pitch -18.10 deg, roll -2.57 deg; physical outputs OUT1=1371, OUT2=1411, OUT3=1123, OUT4=1422 us as transcribed during session | Front mean 1416.5 us vs rear 1247 us; +169.5 us differential; single snapshot, not a PID gain or thrust measurement |
| Radio correction | Operator reported correct response after pitch-channel reversal through Mission Planner | Exact final parameter value not recorded |
| Subsequent lift | Operator reported approximately 0.20 m lift and substantial vibration | No duration, calibrated altitude, stable hover, or measured performance established |
| DataFlash | Mission Planner LOG_ENTRY timeout; no recovered flight logs | Cause unconfirmed |

## Required work before flight qualification

Inspect/replace damaged frame and power-distribution PCB, check motors and propellers, verify battery/ESC/motor compatibility under load and battery monitor, verify radio directions and link reliability, collect repeatable bench PWM/attitude data, recover flight logs, confirm safe failsafe behavior and demonstrate stable controlled flight before tuning gains.

No measured thrust, efficiency, flight duration, attitude tracking error or comparison with stock firmware is available. The reported lift is a proof-of-concept observation only, not a quantitative performance result. Neither the radio reversal nor the firmware is established as the sole cause of the initial crash.
