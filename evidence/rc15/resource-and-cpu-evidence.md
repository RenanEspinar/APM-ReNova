# RC15 resource and CPU evidence

## Original ArduCopter 3.2.1 vs RC15

The unmodified upstream baseline was linked successfully on 2026-12-12 with AVR-GCC 4.8.1, Arduino 1.0.5 boards.txt and the APM2 Quad target at the same pinned upstream revision used by RC15.

| Metric | Original | RC15 | Difference |
|---|---:|---:|---:|
| Application flash (B) | 243698 | 252578 | +8880 (+3.64%) |
| Flash headroom (B) | 10254 | 1374 | -8880 |
| Static SRAM (B) | 5621 | 5668 | +47 (+0.84%) |
| SRAM before runtime stack/heap (B) | 2571 | 2524 | -47 |
| Configured control-loop frequency (Hz) | 100 | 100 | 0 |
| Nominal CPU frequency (MHz) | 16 | 16 | 0 |
| Native/scoped MAVLink 2 | No | Scoped USB | Added |
| Quad motor output mapping | Fixed | 24 permutations | Added |
| Physical CPU utilization and timing | Unmeasured | Unmeasured | Unknown |

The comparison is based on real compiled binaries, not estimates. Original CI used default optimization flags; RC15 specified -Os, -frandom-seed=renova-avr-1 and -fstack-usage explicitly. Therefore the observed size difference is not a rigorously flag-matched isolation of the firmware modifications. The original baseline also uses the upstream MS5611 barometer implementation, whereas RC15 targets MS5607. There is no demonstrated execution-speed improvement. The original bare-MCU startup reported 1971 bytes free RAM; this is not a physical peak-stack measurement.

Sources: [original raw build audit](stock-reference-ci.json), [original CI job log](https://github.com/RenanEspinar/APM-ReNova/actions/runs/48954351991/job/150568726451), [RC15 CI job log](https://github.com/RenanEspinar/APM-ReNova/actions/runs/49142306787/job/151169833913). Static SRAM and flash values are derived from linked ELF sections, not the size of the textual Intel HEX file.

## Incremental RC14 vs RC15 results — 2026-12-13

Both variants were built by CI from the same ReNova repository commit (`0e960e579c961a7df7f75db2e12cf7d97d41bbe2`), with pinned ArduCopter upstream `36b405fb0b2b3ef77952e8c9f170dbcf1976cb30` and AVR-GCC 4.8.1.

| Metric | RC14 | RC15 | Difference |
|---|---:|---:|---:|
| Application flash used (B) | 252006 | 252578 | +572 |
| Application flash limit (B) | 253952 | 253952 | 0 |
| Flash headroom (B) | 1946 | 1374 | -572 |
| Static SRAM (B) | 5665 | 5668 | +3 |
| SRAM before heap/stack (B) | 2527 | 2524 | -3 |
| Nominal main loop (Hz) | 100 | 100 | 0 |
| Nominal loop period (ms) | 10 | 10 | 0 |

RC15 uses 99.46% of the application flash budget and 69.19% of the 8192-byte SRAM capacity statically. The remaining 2524 bytes must accommodate runtime stack and heap; it is not measured free RAM during flight. The flash budget excludes the reserved bootloader region. CPU target: ATmega2560, 16 MHz (emulation target and nominal board clock). A 100 Hz configured loop is not a measured execution rate or CPU-load value.

The same-commit comparison isolates the RC14-to-RC15 candidate change, not the difference against unmodified ArduCopter. No CPU-speed improvement is claimed.

Raw audit records: [RC15](audit-ci.json), [RC14](rc14-reference-audit-ci.json). Source: [RC15 job log](https://github.com/RenanEspinar/APM-ReNova/actions/runs/49142306787/job/151169833913), [RC14 job log](https://github.com/RenanEspinar/APM-ReNova/actions/runs/49142306789/job/151169833949). Both JSON files reproduce the audit object printed by the respective CI job.

## Verification scope

RC15 passed two clean builds with identical HEX hashes, bare-MCU startup smoke testing, scoped protocol tests, motor-map permutation tests, CH7 state-machine tests, calibration, battery/barometer checks, and offline regression gates. CI audited 1823 tracked upstream files: 17 modified, 1806 unchanged, excluding newly generated/untracked files from this count. All 186 existing EEPROM parameter IDs were preserved. DataFlash, AutoTune, PosHold, fence, sonar, camera and mount were enabled at build time; this is not proof of physical operation. See [complete release evidence](https://github.com/RenanEspinar/APM-ReNova/releases/tag/v1.0-RC15) for logs, linker map, stack-usage files, and source manifest.

## CPU measurements still required

The historical firmware fills MAVLink SYS_STATUS.load from `scheduler.load_average(MAIN_LOOP_MICROS)*1000`; divide the raw value by 10 to obtain percent scheduler-load estimate. This is not an independent cycle counter or worst-case execution-time measurement. In the upstream implementation the estimate is based on recorded spare scheduler time. The PM DataFlash record includes NLon, NLoop and MaxT (long-loop count, loop count, maximum loop interval); these are useful complementary measurements. DataFlash downloads currently have an unresolved timeout in the reported hardware.

Use the read-only telemetry capture script [capture_cpu_load.py](../../tools/capture_cpu_load.py) to record timestamped SYS_STATUS samples with actuators disconnected and propellers removed. Compare stock, RC14 and RC15 under matched sensor, serial baud, telemetry stream and parameter configurations. Repeat each condition at least three times. Report median, p95, maximum, sample count and missing intervals; do not interpret host receive timestamps as flight loop intervals. Add PM records or independent timer instrumentation before drawing conclusions about deadlines, stack high-water mark or real-time headroom.

**No physical CPU utilization, loop jitter, peak stack, latency or flight performance measurements have been verified yet.** The preliminary lift report is separate from the resource audit.
