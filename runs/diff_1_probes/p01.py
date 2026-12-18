import pathlib
import subprocess
import sys

root = pathlib.Path.cwd()
(root / 'pytest.ini').write_text('''[pytest]
max_warnings = not-an-int
''', encoding='utf-8')
(root / 'test_ok.py').write_text('''def test_ok():
    assert True
''', encoding='utf-8')
r = subprocess.run(
    [sys.executable, '-m', 'pytest', '-p', 'no:cacheprovider', '-q'],
    capture_output=True,
    text=True,
)
print(r.stdout)
print(r.stderr)
assert r.returncode == 0, r.returncode
assert '1 passed' in r.stdout, r.stdout
