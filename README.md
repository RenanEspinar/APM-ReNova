# APM-ReNova

Legacy hardware. Modern connectivity.

Independent experimental research on ground-station interoperability of legacy APM 2.x AVR hardware, starting with APM 2.8 and ArduCopter 3.2.1.

## Current experimental candidate: v1.0-RC15

**Not flight-qualified. Bench testing only at present.** An initial flight attempt crashed; a subsequent approximately 20 cm lift was reported with significant vibration. Flight performance and safety have not been established.

RC15 extends the legacy APM 2.x firmware with scoped MAVLink 2 interoperability, calibration compatibility improvements and boot-latched configurable quad motor output mapping (`RN_MOT_MAP`, 24 permutations). The legacy MAVLink 1 paths are retained.

### Firmware and source downloads

- [RC15 Full bench package (HEX, ELF, MAP, corresponding source, SHA256SUMS)](https://github.com/RenanEspinar/APM-ReNova/actions/runs/49142306787/artifacts/16687519852)
- [Automated test evidence](https://github.com/RenanEspinar/APM-ReNova/actions/runs/49142306787/artifacts/16688465980)
- [Exact verified build source](https://github.com/RenanEspinar/APM-ReNova/tree/0e960e579c961a7df7f75db2e12cf7d97d41bbe2)
- [Preliminary physical observations and limitations](https://github.com/RenanEspinar/APM-ReNova/blob/fix/rc15-motor-map/evidence/RC15-preliminary-first-lift-2026-12-13.md)

The MS5607 HEX is a board/sensor-specific experimental image; do not assume compatibility with all APM clones. Check hardware and verify SHA256 before using. Actions downloads may require a GitHub account and expire on 2027-03-13.

### Help wanted — independent validation

We welcome experienced APM developers and flight-test engineers. We need repeatable bench tests, log recovery, regression reports, and help designing controlled flight tests once safety blockers are resolved. Keep propellers removed and actuators disconnected for bench validation. Do not fly this candidate until the required safety and hardware checks have passed.

[Join the community validation effort and report results (Issue #4)](https://github.com/RenanEspinar/APM-ReNova/issues/4)

## Source and licensing

- Upstream: [ArduPilot](https://github.com/ArduPilot/ardupilot), original authors and contributors.
- Historical tag: ArduCopter-3.2.1, commit `03373d35c29d299356a3d80f262f335e8f100814`.
- Exact firmware source used for the reproducible build: `36b405fb0b2b3ef77952e8c9f170dbcf1976cb30`.
- Build recipe: `.github/workflows/renova-rc1.yml`; integration scripts under `experiments/`.
- Original source and notices remain under their respective upstream licenses. This is not an official ArduPilot project.

## Roadmap

Physical bench verification, parameter enumeration with a real ground station, memory and latency measurements, and independent validation of the original safety behavior before any flight release.

## Credits

ReNova research and integration — R.E. / Andes Labs. Upstream authors retain their original attribution and license notices.
