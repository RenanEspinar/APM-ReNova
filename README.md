# APM-ReNova

Legacy hardware. Modern connectivity.

Independent experimental project studying recovery and ground-station interoperability of legacy APM 2.x AVR boards, starting with APM 2.8 and ArduCopter 3.2.1.

## v1.0-RC1 — bench research prerelease

Firmware startup identification: `ArduCopter V3.2.1 ReNova RC1`.

- 26 legacy telemetry message IDs enabled for unsigned MAVLink 2 TX on USB, when sufficient UART space is available.
- Read-only MAVLink 2 RX for parameter list/read; legacy MAVLink 1 paths retained.
- CRC validation and recovery after 250 ms inactivity.
- 5,462 automated wire/integration checks; 27 synthetic parameter transfer sessions, 7,488 parameters recovered.
- Linked firmware: 245,232 bytes Flash, 5,638 bytes static SRAM. Bare MCU initialization: 1,954 bytes reported free RAM.

[Build and evidence](https://github.com/RenanEspinar/APM-ReNova/actions/runs/48975254941)

Experimental **bench-only** candidate. Not flight validated. No claim of full MAVLink 2, Mission Planner or QGroundControl compatibility. No new MAVLink 2 write, mission or flight command handlers. Do not connect actuators or propellers for these tests.

## Source and attribution

- Upstream: [ArduPilot](https://github.com/ArduPilot/ardupilot), original authors and contributors.
- Historical tag: [ArduCopter-3.2.1](https://github.com/ArduPilot/ardupilot/tree/ArduCopter-3.2.1), commit `03373d35c29d299356a3d80f262f335e8f100814`.
- Exact upstream source used for this build: `36b405fb0b2b3ef77952e8c9f170dbcf1976cb30`.
- ReNova build revision: `355fba0e6a2d3eb6585f180c9d64669f2e19cb00`.
- Reproduction: see [RC1 workflow](.github/workflows/renova-rc1.yml) and integration scripts under `experiments/`. Original source and notices remain under their respective upstream licenses.

APM-ReNova is independent and is not an official ArduPilot project.

<!-- ReNova project origin: Renan Espinar. -->
