import pytest
from ai_controller.calibration.service import Session, offsets, parse_table, joint


def table(values):
    return '\t'.join(map(str, range(16))) + '\n' + '\t'.join(map(str, values))


def test_parser():
    assert parse_table('boot\n' + table([0]*16)) == [0]*16
    with pytest.raises(ValueError):
        parse_table('boot 16 offsets 0')


@pytest.mark.parametrize('bad', [[0]*15, [128]*16, [True]*16, ['0']*16])
def test_invalid_offsets(bad):
    with pytest.raises(ValueError):
        offsets(bad)


def test_confirmation_and_protocol(tmp_path):
    calls = []
    values = [0]*16
    def exchange(command):
        calls.append(command)
        if command.startswith('c8 '):
            values[8] = int(command.split()[1])
        return 'saved\n' if command == 's' else table(values)
    session = Session(exchange, tmp_path/'history')
    with pytest.raises(PermissionError):
        session.preview()
    assert calls == []
    session.preview(True)
    with pytest.raises(PermissionError):
        session.save()
    session.adjust(joint('front_left_upper'), 1, True)
    session.save(True)
    assert calls == ['c', 'c8 1', 's']
    path = tmp_path/'profile.json'
    session.export(path)
    assert session.load(path)[8] == 1
    with pytest.raises(FileExistsError):
        session.export(path)
    with pytest.raises(ValueError):
        session.adjust(8, 2, True)
    with pytest.raises(ValueError):
        joint('4')


def test_fault_blocks_retry(tmp_path):
    calls = []
    def broken(command):
        calls.append(command)
        raise TimeoutError('lost connection')
    session = Session(broken, tmp_path/'history')
    with pytest.raises(TimeoutError):
        session.preview(True)
    with pytest.raises(RuntimeError):
        session.preview(True)
    assert calls == ['c']


def test_cli_default_never_opens_serial(monkeypatch, tmp_path):
    import sys
    from ai_controller.calibration.__main__ import main
    monkeypatch.setattr(sys, 'argv', ['calibration', '--port', '/nonexistent',
                                    '--history', str(tmp_path/'history')])
    replies = iter(['preview', 'MOVE', 'exit'])
    monkeypatch.setattr('builtins.input', lambda _: next(replies))
    main()
    assert '"command": "c"' in (tmp_path/'history').read_text()


def test_hardware_open_requires_confirmation(monkeypatch):
    import sys
    from ai_controller.calibration.__main__ import main
    monkeypatch.setattr(sys, 'argv', ['calibration', '--hardware-approved', '--port', '/nonexistent'])
    monkeypatch.setattr('builtins.input', lambda _: 'NO')
    main()


def test_original_backup_and_limit(tmp_path):
    calls = []
    values = [0]*16
    values[8] = 9
    def exchange(command):
        calls.append(command)
        return table(values)
    session = Session(exchange, tmp_path/'history')
    session.preview(True)
    original = session.backup.read_text()
    assert session.load(session.backup)[8] == 9
    with pytest.raises(ValueError, match='9'):
        session.adjust(8, 1, True)
    assert calls == ['c']
    session.preview(True)
    assert session.backup.read_text() == original
