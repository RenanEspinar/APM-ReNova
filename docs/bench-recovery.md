# Bench recovery and compatibility plan

Status: experimental; no hardware validation yet.

1. Remove propellers, disconnect ESCs, battery and peripheral sensors.
2. Use USB alone and record LED activity and Windows COM enumeration.
3. Record raw serial telemetry with a local capture utility. The offline analyzer does not open a serial port or transmit commands.
4. Run `python tools/inspect_heartbeat.py capture.bin`. A valid CRC heartbeat confirms that a MAVLink 1 heartbeat was received; no heartbeat does not by itself establish a hardware failure.
5. Run `python -m unittest discover -s tests` for synthetic unit tests.
6. Inventory the historical build dependencies and compare flash/RAM footprints before modifying firmware.

Modern ground-station compatibility is not established. The diagnostic only recognizes MAVLink 1 HEARTBEAT messages; it is not a MAVLink 2 bridge, flight controller, flasher, or full parser.
