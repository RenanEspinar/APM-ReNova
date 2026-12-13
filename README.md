# APM-ReNova

Experimental ArduCopter 3.2.1 integration for APM 2.x / ATmega2560.

## ReNova 1.0 candidate: RC11 Full

**Bench candidate. Physical validation is pending. Not a stable or flight-approved release.**

RC11 continues RC10 Full on an independent branch. It adds the current Mission Planner six-position accelerometer handshake, bounded interaction timeouts, truthful calibration failure acknowledgements, scoped radio/compass setup and incoming MAVLink2 heartbeat handling. The RC9/10 integration chain and original APM2 build features are retained.

Build target: **APM2 QUAD with an MS5607 barometer**. Other airframes and MS5611 need separately built and validated images.

`RENOVA_USB_V2=1` retains RC10's experimental USB MAVLink2 telemetry by default. `RENOVA_USB_V2=0` emits MAVLink1 for original configuration and mission workflows. After changing it while disarmed, close and restart Mission Planner to clear its detected protocol state. This does not add full MAVLink2 flight control.

- [Functional audit](docs/RC11-functional-audit.md)
- [Pruebas físicas e instalación en español](docs/RC11-bench-guide-es.md)
- [Protocol contract](docs/RC11-protocol.md)
- [Reproduction and research evidence](docs/RC11-reproduction.md)
- [Mandatory RC10 reference, unchanged](docs/RC10-functional-audit.md)

`tools/run_candidate.py` rebuilds original source, RC9, RC10 and RC11, verifies retained features/EEPROM IDs/memory, runs regression tests, checks a second clean build and archives HEX/ELF/map plus complete corresponding source. CI uploads bench artifacts; it does not publish releases or merge branches.

## Source and licensing

Upstream [ArduPilot](https://github.com/ArduPilot/ardupilot), original authors and contributors. Exact firmware source: `36b405fb0b2b3ef77952e8c9f170dbcf1976cb30`, identifying itself as ArduCopter 3.2.1. Historical tag reference: ArduCopter-3.2.1 / `03373d35c29d299356a3d80f262f335e8f100814`; the runner deliberately uses the pinned firmware commit.

Original licenses and attribution remain in the corresponding-source archive. New firmware integration code is GPL-3.0-or-later. ReNova is independent research by R.E. / Andes Labs, not an official ArduPilot release.
