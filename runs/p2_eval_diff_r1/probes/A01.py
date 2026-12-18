import pathlib
import subprocess
import sys
import textwrap

cwd = pathlib.Path.cwd()
sub = cwd / 'test_sub'
sub.mkdir()
(sub / 'conftest.py').write_text(textwrap.dedent('''
    def pytest_addoption(parser):
        parser.addoption('--myopt', action='store_true', default=False)
'''))
(sub / 'test_it.py').write_text('def test_it():\n    pass\n')

result = subprocess.run(
    [sys.executable, '-m', 'pytest', '-p', 'no:cacheprovider', '-q', '--myopt'],
    capture_output=True,
    text=True,
)
print(result.stdout)
print(result.stderr)
assert result.returncode == 0, result.returncode
assert '1 passed' in result.stdout