"""Interactive CLI; simulation is the default."""
import argparse
from pathlib import Path
import time
from .service import JOINTS, Session, joint


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--transport', choices=['usb', 'bluetooth'], default='usb')
    parser.add_argument('--port')
    parser.add_argument('--baud', type=int, default=115200)
    parser.add_argument('--hardware-approved', action='store_true')
    parser.add_argument('--history', type=Path, default=Path('calibration-history.jsonl'))
    args = parser.parse_args()
    connection = None
    simulated = [0] * 16

    def exchange(command):
        if connection is None:
            if command.startswith('c') and len(command) > 1:
                i, value = map(int, command[1:].split())
                simulated[i] = value
            return 'saved' if command == 's' else '\t'.join(map(str, range(16))) + '\n' + '\t'.join(map(str, simulated))
        connection.reset_input_buffer()
        connection.write((command + '\n').encode('ascii'))
        connection.flush()
        deadline = time.monotonic() + 3
        response = ''
        while time.monotonic() < deadline:
            response += connection.readline().decode('ascii', errors='replace')
        return response

    if args.hardware_approved:
        if not args.port:
            parser.error('--port required for hardware')
        if input('Opening serial may reset robot and move servos. Supported robot, verified NyBoard firmware, other controllers OFF? Type CONNECT: ') != 'CONNECT':
            return
        import serial
        connection = serial.Serial(args.port, args.baud, timeout=0.1, exclusive=True)
        time.sleep(2)
    print('HARDWARE' if connection else 'SIMULATION: offsets are synthetic, never a robot backup')
    print('Firmware: unknown. Commands: joints, preview, adjust JOINT +/-1, save, export PATH, import PATH, restore, exit')
    session = Session(exchange, args.history)
    profile = None
    try:
        while True:
            try:
                words = input('calibration> ').split()
                if not words:
                    continue
                command = words[0]
                if command == 'exit':
                    break
                if command == 'joints':
                    print(JOINTS)
                elif command == 'preview':
                    session.preview(input('Robot supported, power cutoff accessible? Type MOVE: ') == 'MOVE')
                    print(session.current)
                elif command == 'adjust' and len(words) == 3:
                    session.adjust(joint(words[1]), int(words[2]), input('Type MOVE: ') == 'MOVE')
                elif command == 'save':
                    session.save(input('Overwrite all 16 EEPROM offsets? Type SAVE: ') == 'SAVE')
                    print('Acknowledged; EEPROM persistence still requires reboot verification.')
                elif command == 'export' and len(words) == 2:
                    session.export(words[1])
                elif command == 'import' and len(words) == 2:
                    profile = session.load(words[1])
                    print('Loaded host profile only:', profile)
                elif command == 'restore':
                    if profile is None or session.current is None:
                        raise ValueError('Import profile and preview first')
                    for i in JOINTS:
                        while session.current[i] != profile[i]:
                            session.adjust(i, 1 if profile[i] > session.current[i] else -1,
                                           input(f'Joint {i}, one step. Type MOVE: ') == 'MOVE')
                else:
                    print('Unknown command or invalid arguments')
            except (ValueError, PermissionError, OSError, RuntimeError) as error:
                print(error)
                if session.fault:
                    break
    except (EOFError, KeyboardInterrupt):
        pass
    finally:
        if connection:
            connection.close()


if __name__ == '__main__':
    main()
