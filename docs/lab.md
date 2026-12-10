# ReNova Lab: offline validation

Run from the repository root using Python 3:

```sh
python -m unittest discover -s tests -v
python -m tools.replay_lab --count 1000 --seed 42 --drop 0.1 --corrupt 0.1
```

The deterministic generator emits synthetic MAVLink 1 HEARTBEAT packets into memory. An independently implemented bitwise CRC creates reference frames. Fault injection introduces dropped packets, invalid checksums and noise. The report compares offsets and sequence numbers against the expected frames, including sequence rollover.

This is a protocol test, not a vehicle dynamics simulator, SITL environment, hardware test, performance benchmark of AVR, or proof of flight safety. It never connects to a device or sends commands.

## Next validation gates

- Establish historical AVR build provenance and document toolchain versions and memory footprint.
- Reproduce historical SITL in an isolated environment.
- Compare recorded, read-only message fields with current MAVLink definitions before evaluating ground-station display interoperability.
- Maintain a matrix of actual verified capabilities, unsupported features, and test evidence.
