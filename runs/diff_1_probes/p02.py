import pathlib
import subprocess
import sys

root = pathlib.Path.cwd()
(root / 'test_warns_match.py').write_text('''import warnings
import pytest

def f():
    warnings.warn('hello', UserWarning)
    return 42

def test_warns_function_form_with_match():
    assert pytest.warns(UserWarning, f, match='hello') == 42
''', encoding='utf-8')
r = subprocess.run(
    [sys.executable, '-m', 'pytest', '-p', 'no:cacheprovider', '-q', 'test_warns_match.py'],
    capture_output=True,
    text=True,
)
print(r.stdout)
print(r.stderr)
assert r.returncode == 0, r.returncode
assert '1 passed' in r.stdout, r.stdout
