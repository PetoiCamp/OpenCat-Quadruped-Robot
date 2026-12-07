"""Calibration protocol. No serial discovery or connection at import time."""
import json
from pathlib import Path

JOINTS = {0: 'head', 8: 'front_left_upper', 9: 'front_right_upper',
          10: 'back_right_upper', 11: 'back_left_upper', 12: 'front_left_lower',
          13: 'front_right_lower', 14: 'back_right_lower', 15: 'back_left_lower'}


def joint(value: str) -> int:
    index = int(value) if value.isdecimal() else next(
        (i for i, name in JOINTS.items() if name == value), -1)
    if index not in JOINTS:
        raise ValueError('Unknown or unused Bittle joint')
    return index


def offsets(values):
    if not isinstance(values, list) or len(values) != 16:
        raise ValueError('Expected exactly 16 offsets')
    if any(type(v) is not int or not -128 <= v <= 127 for v in values):
        raise ValueError('Offsets must be signed 8-bit integers')
    return values.copy()


def parse_table(response: str) -> list[int]:
    lines = response.splitlines()
    for first, second in zip(lines, lines[1:]):
        if first.split() == [str(i) for i in range(16)]:
            try:
                return offsets([int(v) for v in second.split()])
            except ValueError:
                continue
    raise ValueError('No complete calibration table; connection must be reopened')


class Session:
    def __init__(self, exchange, history: Path):
        self.exchange = exchange
        self.history = history
        self.current = None
        self.fault = False
        self.backup = None

    def command(self, command):
        if self.fault:
            raise RuntimeError('Session faulted; reopen connection')
        try:
            response = self.exchange(command)
            with self.history.open('a') as stream:
                stream.write(json.dumps({'command': command, 'response': response}) + '\n')
            return response
        except Exception:
            self.fault = True
            raise

    def preview(self, confirmed=False):
        if not confirmed:
            raise PermissionError('Movement confirmation required')
        try:
            self.current = parse_table(self.command('c'))
            if self.backup is None:
                from uuid import uuid4
                self.backup = self.history.with_name(f'original-calibration-{uuid4().hex}.json')
                self.export(self.backup)
        except Exception:
            self.fault = True
            raise

    def adjust(self, index, delta, confirmed=False):
        if not confirmed:
            raise PermissionError('Movement confirmation required')
        if self.current is None or index not in JOINTS or type(delta) is not int or delta not in (-1, 1):
            raise ValueError('Read offsets first; adjustment must be +/-1')
        target = self.current.copy()
        target[index] += delta
        offsets(target)
        # Conservative host policy, not a firmware/mechanical safety guarantee.
        if abs(target[index]) > 9:
            raise ValueError('Host adjustment policy limits offsets to +/-9')
        try:
            actual = parse_table(self.command(f'c{index} {target[index]}'))
            if actual != target:
                raise ValueError('Unexpected offset readback')
            self.current = actual
        except Exception:
            self.fault = True
            raise

    def save(self, confirmed=False):
        if not confirmed or self.current is None:
            raise PermissionError('Explicit save confirmation and readback required')
        if 'saved' not in self.command('s').splitlines():
            self.fault = True
            raise ValueError('Save acknowledgement missing; do not retry automatically')

    def export(self, path):
        if self.current is None:
            raise ValueError('No offsets available')
        with Path(path).open('x') as stream:
            json.dump({'schema': 1, 'source': 'host-session-not-verified-EEPROM',
                       'offsets': self.current}, stream, indent=2)

    @staticmethod
    def load(path):
        data = json.loads(Path(path).read_text())
        if data.get('schema') != 1:
            raise ValueError('Unsupported profile schema')
        return offsets(data['offsets'])
