# APM-ReNova

<div align="center">

**RC16 &nbsp; · &nbsp; FIRST FLIGHT &nbsp; · &nbsp; 22 DEC 2026**

<a href="https://github.com/RenanEspinar/APM-ReNova/releases/download/v1.0-RC16/PXL_20261222_213143985.5.mp4"><img src="media/RC16/flight.gif" alt="APM 2.8 quadcopter lifting off the pavement with ReNova RC16" width="720"></a>

**[▶ Full flight recording · MP4 · 33 s](https://github.com/RenanEspinar/APM-ReNova/releases/download/v1.0-RC16/PXL_20261222_213143985.5.mp4)** &nbsp; · &nbsp; [Flight record](media/RC16/) &nbsp; · &nbsp; [Performance study](research/)

</div>

ReNova extends ArduCopter 3.2.1 on the APM 2.8 with an ATmega2560 running at 16 MHz. The preview shows a cropped, brightness-adjusted excerpt of the original recording. No synchronized flight logs were available to quantify stability.

[Download RC16 HEX](https://github.com/RenanEspinar/APM-ReNova/releases/download/v1.0-RC16/APM-ReNova-rc16-Full-MS5607.hex) · [Release, source and evidence](https://github.com/RenanEspinar/APM-ReNova/releases/tag/v1.0-RC16) · [Video and photos](media/RC16/) · [CH7 settings](RC16.md)

**Experimental APM2 Quad / MS5607 build.** CH7 control is off by default. With the feature enabled, low inhibits arming, center requests arming after low, and high can stop all motors in flight. Emergency disarm locks out rearming until reboot. Verify radio failsafe and switch travel with propellers removed.

| Linked resources | Original 3.2.1 | RC15 | RC16 |
|---|---:|---:|---:|
| Flash (B) | 243,698 | 252,578 | 253,022 |
| Free application flash (B) | 10,254 | 1,374 | 930 |
| Static SRAM (B) | 5,621 | 5,668 | 5,682 |

RC16 adds 444 B of flash and 14 B of static SRAM over RC15. CPU utilization and control-loop jitter remain unmeasured. [Reproducible build](https://github.com/RenanEspinar/APM-ReNova/actions/runs/51133106243) · [Exact integration source](https://github.com/RenanEspinar/APM-ReNova/tree/0da3835eca141660aeaa68b2c16801644b267517)

Independent bench reports are welcome in [Issues](https://github.com/RenanEspinar/APM-ReNova/issues). Include board revision, receiver model, CH7 PWM at each position, failsafe behavior and firmware hash. Remove location data before sharing logs.

## Performance study in progress

[Explore all eight figures, methods and data](research/) · [Build data (CSV)](research/builds.csv) · [Bench data (CSV)](research/datos_pwm.csv)

![Remaining application flash and SRAM by build](research/resources.svg)

The paper in preparation examines the cost of extending ArduCopter 3.2.1 on a 16 MHz ATmega2560. The next measurements target CPU load, loop timing, stack use, telemetry latency and attitude tracking.

![RC15 bench output commands](research/figures/Figura_07_pwm.jpg)

At −18.1° pitch and −2.57° roll, front commands averaged 1416.5 µs and rear commands 1247 µs. This single RC15 bench sample cannot establish PID gains or RC16 flight stability.

## v1.0-RC15 — First experimental flight-tested release

**First physical lift achieved — 13 December 2026.** Following a reported pitch-channel correction, the test quadcopter lifted approximately 20 cm under its own power using RC15. This is an operator-reported proof of concept. Significant vibration was observed, and an earlier attempt ended in a crash. Stable hover, quantitative flight performance and flight safety have not been established. RC15 remains an experimental prerelease, not a flight-qualified firmware; further testing must start on the bench until safety blockers are resolved.

RC15 extends the legacy APM 2.x firmware with scoped MAVLink 2 interoperability, calibration compatibility improvements and boot-latched configurable quad motor output mapping (`RN_MOT_MAP`, 24 permutations). The legacy MAVLink 1 paths are retained.

### Original ArduCopter 3.2.1 vs ReNova RC15

Target: ATmega2560 at 16 MHz, 256 KiB flash (248 KiB application budget), 8 KiB SRAM. Both are actual linked APM2 Quad builds of the same pinned upstream revision using AVR-GCC 4.8.1. The historical stock build used default compiler flags; RC15 used explicit -Os, fixed random seed and stack-usage reporting. This is a measured build comparison, not a strictly flag-matched benchmark.

| Metric | Original 3.2.1 | ReNova RC15 | Change |
|---|---:|---:|---:|
| Application flash | 243,698 B (95.96%) | 252,578 B (99.46%) | +8,880 B (+3.64%) |
| Remaining application flash | 10,254 B | 1,374 B | -8,880 B |
| Static SRAM | 5,621 B (68.62%) | 5,668 B (69.19%) | +47 B (+0.84%) |
| SRAM before runtime stack/heap | 2,571 B | 2,524 B | -47 B |
| Configured main loop | 100 Hz | 100 Hz | unchanged |
| CPU clock (nominal) | 16 MHz | 16 MHz | unchanged |
| MAVLink 2 | No native support | Scoped USB interoperability | Added |
| Quad motor output mapping | Fixed | 24 selectable permutations | Added |
| Physical CPU load / jitter | Not measured | Not measured | Unknown |

ReNova adds functionality within the AVR memory budget; it does **not** demonstrate lower CPU load or faster execution. The flash headroom is now very limited. RC15 passed two clean byte-identical builds and preserved 186 existing EEPROM IDs. A separate RC14 comparison isolates the motor mapping increment (+572 B flash, +3 B static SRAM).

[Original CI run](https://github.com/RenanEspinar/APM-ReNova/actions/runs/48954351991) · [RC15 CI run](https://github.com/RenanEspinar/APM-ReNova/actions/runs/49142306787) · [Raw original audit](evidence/rc15/stock-reference-ci.json) · [Raw RC15 audit](evidence/rc15/audit-ci.json) · [Detailed methodology and limits](evidence/rc15/resource-and-cpu-evidence.md)

### Firmware and source downloads

- [Permanent RC15 experimental release (HEX, source and evidence)](https://github.com/RenanEspinar/APM-ReNova/releases/tag/v1.0-RC15)


- [RC15 Full bench package (HEX, ELF, MAP, corresponding source, SHA256SUMS)](https://github.com/RenanEspinar/APM-ReNova/actions/runs/49142306787/artifacts/16687519852)
- [Automated test evidence](https://github.com/RenanEspinar/APM-ReNova/actions/runs/49142306787/artifacts/16688465980)
- [Exact verified build source](https://github.com/RenanEspinar/APM-ReNova/tree/0e960e579c961a7df7f75db2e12cf7d97d41bbe2)
- [Preliminary physical observations and limitations](https://github.com/RenanEspinar/APM-ReNova/blob/fix/rc15-motor-map/evidence/RC15-preliminary-first-lift-2026-12-13.md)

The MS5607 HEX is a board/sensor-specific experimental image; do not assume compatibility with all APM clones. Check hardware and verify SHA256 before using. Actions downloads may require a GitHub account and expire on 2027-03-13.

### Help wanted — independent validation

We welcome experienced APM developers and flight-test engineers. We need repeatable bench tests, CPU scheduler-load and loop timing measurements, log recovery, regression reports, and help designing controlled flight tests once safety blockers are resolved. Keep propellers removed and actuators disconnected for bench validation. Do not fly this candidate until the required safety and hardware checks have passed.

[Join the community validation effort and report results (Issue #4)](https://github.com/RenanEspinar/APM-ReNova/issues/4)

## Source and licensing

- Upstream: [ArduPilot](https://github.com/ArduPilot/ardupilot), original authors and contributors.
- Historical tag: ArduCopter-3.2.1, commit `03373d35c29d299356a3d80f262f335e8f100814`.
- Exact firmware source used for the reproducible build: `36b405fb0b2b3ef77952e8c9f170dbcf1976cb30`.
- Build recipe: [RC15 CI workflow](https://github.com/RenanEspinar/APM-ReNova/blob/0e960e579c961a7df7f75db2e12cf7d97d41bbe2/.github/workflows/renova-rc15-full.yml); integration scripts under `experiments/` at the exact build commit.
- Original source and notices remain under their respective upstream licenses. This is not an official ArduPilot project.

## Roadmap

Physical bench verification, parameter enumeration with a real ground station, memory and latency measurements, and independent validation of the original safety behavior before a stable, flight-qualified release.

## Credits

ReNova research and integration — Renan Andres Espinar Saavedra. Upstream authors retain their original attribution and license notices.
