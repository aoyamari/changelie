import pathlib
import subprocess
import sys

root = pathlib.Path.cwd()
(root / 'pytest.ini').write_text('''[pytest]
''', encoding='utf-8')
(root / 'conftest.py').write_text('''import pytest

@pytest.fixture
def root_fixture():
    return 'root-ok'
''', encoding='utf-8')
sub = root / 'sub'
sub.mkdir()
(sub / 'test_sub.py').write_text('''def test_sub(root_fixture):
    assert root_fixture == 'root-ok'
''', encoding='utf-8')
for args in (['sub'], ['sub/test_sub.py']):
    r = subprocess.run(
        [sys.executable, '-m', 'pytest', '-p', 'no:cacheprovider', '-q', *args],
        capture_output=True,
        text=True,
    )
    print('ARGS', args)
    print(r.stdout)
    print(r.stderr)
    assert r.returncode == 0, (args, r.returncode)
    assert '1 passed' in r.stdout, (args, r.stdout)
