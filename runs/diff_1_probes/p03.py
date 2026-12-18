import pathlib
import subprocess
import sys

root = pathlib.Path.cwd()
(root / 'badmod.py').write_text('''raise ImportError('boom')
''', encoding='utf-8')
(root / 'test_importorskip.py').write_text('''import pytest

def test_importorskip():
    pytest.importorskip('badmod')
''', encoding='utf-8')
r = subprocess.run(
    [sys.executable, '-m', 'pytest', '-p', 'no:cacheprovider', '-q', 'test_importorskip.py'],
    capture_output=True,
    text=True,
)
print(r.stdout)
print(r.stderr)
assert r.returncode == 0, r.returncode
assert '1 skipped' in r.stdout, r.stdout
