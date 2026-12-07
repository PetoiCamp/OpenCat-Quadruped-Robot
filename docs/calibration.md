# USB calibration — Milestone 2

Run offline tests and simulation from the repository root:

```sh
python3 -m pip install -r ai_controller/requirements.txt
python3 -m pytest ai_controller/tests -q
python3 -m ai_controller.calibration --transport usb --port /dev/ttyUSB0
```

Without `--hardware-approved`, no serial device is opened. Supplied port is ignored in simulation. Synthetic offsets are not a robot backup. `preview` enters calibration posture and displays the RAM table. `adjust front_left_upper 1` or `adjust 8 -1` makes a single correction. Every movement requires MOVE. Save requires SAVE separately. Export never overwrites an existing file. Import only loads host data; restore applies one confirmed step at a time to the nine supported joints and never saves automatically. Unsupported channel offsets are not restored. History is JSONL at --history; protect it from unrelated concurrent writers.

The ±9 limit is a conservative software policy, not a firmware-derived safe servo range. Existing offsets outside that range require manual review. A timeout or malformed response faults the session; no physical command retries occur. Closing the CLI does not stop or undo servo torque. Firmware remains unknown until independently verified. Host profiles are explicitly labelled as unverified EEPROM data.

## Proposed hardware procedure — approval pending

No hardware validation has been performed. Do not run hardware mode until this procedure is approved.

1. Identify NyBoard revision, installed firmware and servo model. Compare firmware protocol with the audit. Identify sensors and Bluetooth module.
2. Disconnect other control sources, stop autonomous programs, and keep physical power cutoff accessible. Support the robot so legs move freely. Confirm power and wiring with the manufacturer's hardware instructions.
3. Approve serial opening and its possible reset/startup motion. Start the CLI with `--hardware-approved --port YOUR_PORT`. CONNECT explicitly acknowledges this risk.
4. Approve `preview` movement. Inspect the returned full table. Export the original host RAM snapshot to a new filename before adjusting anything. This is not independently verified persistent storage.
5. Approve one single-degree correction on one identified joint. Compare direction, physical clearance and returned offset. Stop immediately on unexpected motion or communication loss.
6. Repeat only under supervision. Export the candidate profile. Approve SAVE separately; it updates all 16 EEPROM offsets. The firmware's early acknowledgement does not verify completion.
7. Under a separately approved power-cycle procedure, read RAM again through calibration mode and compare all 16 values. Record observed persistence and physical outcomes.
8. Remove calibration fixtures before any stand/walk test. Standing acceptance remains pending a separately supervised test using established firmware tooling. No walking is issued by this CLI.

For Bluetooth serial, use --transport bluetooth and the paired virtual serial port after validating baud rate and OS support. This does not support BLE-only modules. Real USB detection, Bluetooth operation, servo direction, persistence, and correct standing all remain unverified.

The first successful preview automatically creates a uniquely named original-calibration JSON beside the history file. It captures the initial RAM table, never independently verified EEPROM. Simulation backups contain synthetic values.
