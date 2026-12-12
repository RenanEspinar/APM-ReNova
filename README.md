# APM-ReNova

Legacy hardware. Modern connectivity.

Independent experimental research on ground-station interoperability of legacy APM 2.x AVR hardware, starting with APM 2.8 and ArduCopter 3.2.1.

## Current candidate: v1.0-RC1

**Bench research only; not flight validated.** Keep actuators disconnected and remove propellers. This is a prerelease, not a stable flight firmware.

- USB MAVLink 2 transmission allowlist: 26 message IDs; legacy MAVLink 1 paths retained.
- MAVLink 2 reception: unsigned CRC-valid parameter read/list requests only.
- Incomplete-frame recovery after 250 ms inactivity.
- 5,462 automated protocol checks passed; 27 synthetic transfer sessions recovered all 7,488 parameters.
- Linked AVR image: 245,232 bytes flash; 5,638 bytes static SRAM. Bare-MCU initialization reported 1,954 bytes free RAM.
- No verified full Mission Planner/QGroundControl compatibility, MAVLink 2 writes, mission handling, signing, physical failsafe or flight validation.

[Verified RC1 build and evidence](https://github.com/RenanEspinar/APM-ReNova/actions/runs/48975254941)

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
