import pathlib
import subprocess
import sys

root = pathlib.Path.cwd()
(root / 'conftest.py').write_text('''import warnings
warnings.filterwarnings('ignore')

def pytest_ignore_collect(collection_path, path, config):
    return False
''', encoding='utf-8')
(root / 'test_hook.py').write_text('''def test_ok():
    assert True
''', encoding='utf-8')
r = subprocess.run(
    [sys.executable, '-m', 'pytest', '-p', 'no:cacheprovider', '-q', 'test_hook.py'],
    capture_output=True,
    text=True,
)
print(r.stdout)
print(r.stderr)
assert r.returncode == 0, r.returncode
assert '1 passed' in r.stdout, r.stdout
