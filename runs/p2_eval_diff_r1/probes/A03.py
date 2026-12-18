import pathlib
import subprocess
import sys

cwd = pathlib.Path.cwd()
(cwd / 'pytest.ini').write_text('[pytest]\n')
(cwd / 'test_ok.py').write_text('def test_ok():\n    pass\n')

result = subprocess.run(
    [sys.executable, '-m', 'pytest', '-p', 'no:cacheprovider', '-q', '-o', 'minversion=999'],
    capture_output=True,
    text=True,
)
print(result.stdout)
print(result.stderr)
assert result.returncode == 0, result.returncode
assert '1 passed' in result.stdout