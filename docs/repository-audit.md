# Repository audit — Milestone 1

## Compatibility and protocol

`OpenCat.ino` targets ATmega328P NyBoard, selects BITTLE and NyBoard_V1_2, and enables MAIN_SKETCH. These are source settings, not identification of the connected robot. `src/OpenCat.h` reports N_260806. Exact installed firmware, board revision, servo model, extra sensors, and Bluetooth module remain unverified. Do not assume BiBoard compatibility.

`src/reaction.h`, T_CALIBRATE: `c` disables gyro and enters calibration posture. It prints an index row and 16 RAM offsets through `src/tools.h::printTable`. `c8 1` sets joint 8's absolute offset to 1; it is not incremental. The ±1001 incremental implementation is commented out. Calibration directly calls pwm.writeAngle, bypassing normal motion angle limits. Indices are not safely validated there. Offset storage is int8_t (-128..127), which is a representation limit, not a mechanically safe range.

`s` prints `saved` BEFORE calling saveCalib. `src/eeprom.h::saveCalib` updates all 16 internal EEPROM CALIB entries and derived calibrated zero positions. An acknowledgement cannot prove persistence. `a` reloads RAM offsets from EEPROM; it is not a guaranteed physical stop. `c` returns RAM, not independent EEPROM readback. There is no verified passive calibration query in this path.

## Joint mapping and motion

`ModuleTests/ESP8266WiFiController/calibrationpage.h` identifies head 0, upper legs front-left 8, front-right 9, back-right 10, back-left 11, and corresponding lower legs 12–15. Other channels are excluded from this Bittle tool. Positive correction follows per-channel EEPROM ROTATION_DIRECTION, not a universal clockwise direction.

`src/motion.h::calibratedPWM` clamps normal motion against EEPROM angle limits. Source defaults are in the BITTLE block of OpenCat.h; these do not constrain calibration. `src/InstinctBittle.h` contains calib, balance, rest, sit, up, wkF, wkL, bk, bkL and other skills. `k` loads skills; `m` and `i` provide indexed ASCII motion. No walking commands are added by this milestone.

## Existing utilities and connectivity

`serialMaster` contains SerialCommunication.py, ardSerial.py, config.py and examples. `OpenCatPythonAPI` provides demos and requirements. Existing utilities support serial control but their automatic connection behavior and broader command surface are avoided in the safety-focused CLI. `pyUI/Calibrator.py` sends calibration commands and parses responses, including newer model special cases; those special cases must not be copied to legacy NyBoard blindly. `SkillLibrary` stores Bittle/Nybble skills.

ESP8266WiFiController registers `/`, `/actionpage`, `/action`, `/calibrationpage`, `/calibration`. Actions map via actions.json; calibration forwards c/s at 115200 baud. Its web UI emits ±1001-style offsets, incompatible with this source's disabled incremental handler. WebCoding8266 provides a separate web command interface (`/`, `/status`) and ASCII/binary forwarding. HTTP delivery does not prove movement completion. Neither module is integrated here.

Bluetooth can reuse this serial CLI only when the module exposes an OS virtual serial port using the same firmware protocol and baud rate. BLE GATT is not implemented. Pairing, operating-system driver support, and module identity require hardware inspection.

## Implementation and remaining risks

The new ai_controller.calibration package isolates serial opening, constrains commands to calibration, parses complete tables, restricts adjustments to one degree and a conservative ±9 host policy, exports exclusive-create host profiles, and records command responses. No firmware changes, web UI, control service, Wi-Fi adapter, Kubernetes, or AI integration are included.

Calibration is operator-exclusive: stop all other controllers before connecting; POSIX serial exclusive mode prevents cooperating serial opens but cannot exclude IR, firmware tasks, or external modules. Physical disconnection and operator supervision remain required. Hardware opening can reset NyBoard and trigger startup movement. Source inspection cannot establish mechanical safety or installed firmware compatibility.
