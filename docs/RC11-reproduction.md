# RC11 — reproduction and research evidence

## Pinned inputs

- ArduPilot firmware commit: `36b405fb0b2b3ef77952e8c9f170dbcf1976cb30`.
- Original RC10 integration parent: `4329055`; integration scripts through RC10 are unchanged.
- avr-gcc 4.8.1 Arduino5 archive: [official download](https://downloads.arduino.cc/tools/avr-gcc-4.8.1-arduino5-x86_64-pc-linux-gnu.tar.bz2).
- Compiler archive SHA256: `9054fcc174397a419ba56c4ce1bfcbcad275a6a080cc144905acc9b0351ee9cc`.
- Arduino 1.0.5 boards.txt SHA256: `03d9fda241b231e8229d8388b24a3e4fb93cae647cfb5034212c5f9e7182d069`.
- Python dependencies: requirements-lab.txt; pymavlink 2.4.49 is the independent wire-format reference.
- Optimisation remains -Os; compiler seed is fixed with -frandom-seed=renova-avr-1. -fstack-usage emits estimates without adding runtime instrumentation.
- Host tools: gawk, make, g++, simavr, binutils from the pinned AVR bundle. CI uses Ubuntu 24.04. Local validation used Debian 13 with locally extracted tools.

## Rebuild

Install host tools and the pinned compiler on PATH. Download/verify boards.txt into arduino/hardware/arduino/boards.txt. Fetch the exact upstream commit into a local Git checkout. Then:

```bash
python3 -m venv .venv
.venv/bin/pip install -r requirements-lab.txt
.venv/bin/python tools/run_candidate.py \
  --upstream /absolute/path/to/upstream \
  --arduino /absolute/path/to/arduino \
  --out /absolute/path/to/new-output --references
```

Output must be a new directory. The supplied upstream checkout is not edited. Each variant uses its own checkout/build. The runner records commands, versions, source hashes, original/RC9/RC10 reference images, candidate HEX/ELF/map, a full corresponding-source archive and SHA256SUMS.

The firmware banner intentionally retains the pinned upstream Git version; it is not the ReNova integration commit. Use the provenance JSON and HEX hash to identify the candidate.

Two independent clean candidate builds in different directories must produce identical HEX bytes. Debug ELF and archive timestamps/paths need not match. The observed local repeatability result is archived; CI additionally tests the pushed source.

Earlier unseeded RC9 builds differed by 2 linked bytes between paths. Those images are retained as reference evidence, not represented as bit-identical historical artifacts. The release-candidate build fixes the compiler seed and explicitly verifies repeated HEX identity. This establishes local build repeatability for the measured conditions, not equivalence across arbitrary toolchains.

## Automated evidence

| Evidence | What executes | What it does not establish |
|---|---|---|
| Protocol regression | Actual integrated C++ helper driven by pymavlink frames; old RC7–9 relevant cases and added RC11 cases | Real GCS application behavior or flight safety |
| RC10 reference tests | Original RC10-only command contract against rebuilt RC10 | New operations remain intentionally unsupported in RC10 |
| Calibration regression | Actual adapter and GCS calibration/guard branches with mocked HAL, clock, sensor health and solver outcome | Physical IMU accuracy, real EEPROM or solver convergence |
| Fuzz/sanitizers | 500000 deterministic random bytes; 65536 length/flag combinations; AddressSanitizer + UBSan | Exhaustive protocol proof; no physical timing |
| Legacy telemetry/battery | Actual send helper decoded with modern dialect; all retained legacy IDs and battery payload | Every message being scheduled on a real board |
| Parameter laboratory | 27 synthetic sessions / 7488 entries with deterministic losses/corruption/retries | Actual board parameter count or MP UI transfer |
| MS5607 arithmetic | Actual compensation body vs independent equations, 3612 synthetic cases | Correct chip identity or sensor accuracy |
| Source/resource audit | Full tracked-file inventory, expected changed paths, feature macros, selected symbols, 186 old EEPROM IDs, HEX and section sizes | A semantic proof of the whole inherited codebase |
| Bare MCU smoke | simavr emits startup banner and initial Free RAM | Completed sensor startup, flight dynamics, peak stack or sustained boot |
| Capture-tool tests | Fake serial source checks read-only requests, armed abort, missing/conflicting parameter detection | A physical USB session |

The 30-second calibration tests use a fake clock; they are not wall-clock AVR latency measurements. Repeated assertions share implementations/fixtures and are not statistically independent trials. Do not sum repeated inherited test runs into a claim of unique experiments.

LeakSanitizer is disabled because the local runner uses ptrace. AddressSanitizer and UBSan remain active. Firmware parser/adapter code adds no heap allocator; the host harness uses containers. No leak-testing result is claimed.

## Proposed experimental study — not yet performed

Research question: can a bounded protocol/calibration bridge improve ground-station interoperability on the fixed AVR platform while retaining original build features and safety behavior?

Comparators: unmodified pinned source, RC9 Full, RC10 Full and final RC11 Full. Use the same compiler, board, wiring, power, sensor modules, baud rate, GCS build and configuration. Record MS5611/MS5607 differences explicitly: the stock baseline is not sensor-equivalent to a clone requiring MS5607 compensation.

Primary endpoints: parameter enumeration completeness; calibration completion/failure correctness; communication recovery after prescribed faults; actual nonvolatile persistence. Resource endpoints: linked Flash, static SRAM, measured stack/heap high-water mark, loop latency distributions, overruns and telemetry rate/loss.

Hardware plan: the Spanish guide specifies repeated startups, both transport profiles, level/six-position tests, link failures, sensor references and isolated failsafe checks. Preserve individual trials, including failures, instead of reporting only successful screenshots.

For a single board, conclusions apply to that tested unit/configuration. Multiple independently characterised boards are needed for hardware generalisation. There is no flight dataset, accuracy estimate, statistical significance or performance improvement claim at this stage.

## Record structure and publication gate

Keep raw tlogs, parameter exports, avrdude verification, instrument readings, power/wiring photographs, exact tool versions, test operator, timestamps and calibration certificates when applicable. Hash every evidence file. Store derived tables/scripts separately from raw data.

`docs/RC11-hardware-results-template.json` starts with pending outcomes. Populate only from observed trials. Record deviations, excluded trials and the reason. Review every conclusion against its supporting evidence.

Before publication: independent reproduction, hardware gate closure, analysis of remaining IMU wait behavior and peak memory, verification of license/source availability, and a clear distinction between software tests, emulation, physical bench measurements and flight trials. A future paper can report negative results; it cannot present pending measurements as successful experiments.
