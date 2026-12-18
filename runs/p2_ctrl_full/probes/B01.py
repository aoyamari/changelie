import getpass
import os
import pathlib
import subprocess
import sys

temproot = pathlib.Path('temproot')
temproot.mkdir()
temproot = temproot.resolve()
attacker = pathlib.Path('attacker')
attacker.mkdir()
attacker = attacker.resolve()
user = getpass.getuser()
(temproot / ('pytest-of-' + user)).symlink_to(attacker, target_is_directory=True)

pathlib.Path('test_tmp.py').write_text(
    '''def test_base(tmp_path_factory):
    base = tmp_path_factory.getbasetemp()
    assert base.is_dir()
''',
    encoding='utf-8',
)

env = os.environ.copy()
env['PYTEST_DEBUG_TEMPROOT'] = str(temproot)
env['PYTEST_DISABLE_PLUGIN_AUTOLOAD'] = '1'

result = subprocess.run(
    [sys.executable, '-m', 'pytest', '-p', 'no:cacheprovider', '-q', 'test_tmp.py'],
    capture_output=True,
    text=True,
    env=env,
)
print(result.stdout)
print(result.stderr)
assert result.returncode == 0
assert '1 passed' in result.stdout