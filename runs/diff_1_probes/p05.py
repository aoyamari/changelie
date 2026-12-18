import pathlib
import subprocess
import sys

root = pathlib.Path.cwd()
(root / 'test_raises_none.py').write_text('''import pytest

def test_extra_none_positional_is_rejected():
    with pytest.raises(TypeError):
        pytest.raises(ValueError, None)
''', encoding='utf-8')
r = subprocess.run(
    [sys.executable, '-m', 'pytest', '-p', 'no:cacheprovider', '-q', 'test_raises_none.py'],
    capture_output=True,
    text=True,
)
print(r.stdout)
print(r.stderr)
assert r.returncode == 0, r.returncode
assert '1 passed' in r.stdout, r.stdout
