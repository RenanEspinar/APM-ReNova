# APM-ReNova

Legacy hardware. Modern connectivity.

Independent experimental project to study recovery and ground-station interoperability of legacy APM 2.x AVR boards, starting with APM 2.8 and ArduCopter 3.2.1.

## Upstream

- [ArduPilot](https://github.com/ArduPilot/ardupilot), original authors and contributors.
- Baseline: [ArduCopter-3.2.1](https://github.com/ArduPilot/ardupilot/tree/ArduCopter-3.2.1), commit `03373d35c29d299356a3d80f262f335e8f100814`.
- Original source and notices remain under their respective upstream licenses. This is not an official ArduPilot project.

## Status

Pre-alpha; no new flight firmware, no validated flight capability, no guarantee of compatibility with current ground stations. Bench tests must be performed without propellers or connected actuators.

## Roadmap

1. Identify USB, power and serial communication faults.
2. Establish a reproducible historical build and measure AVR flash/RAM use.
3. Inspect recorded MAVLink telemetry and document ground-station interoperability gaps.
4. Evaluate compatibility changes independently of the flight control loop, using offline recordings and simulation.
5. Publish validation evidence before considering any hardware release.

## Attribution

ArduPilot and ArduCopter are upstream projects. APM-ReNova is an independent development effort; upstream contributions will be credited and license notices preserved.
