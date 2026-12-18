import pathlib
import subprocess
import sys

pathlib.Path('test_eg_hidden.py').write_text(
    '''import sys

if sys.version_info < (3, 11):
    from exceptiongroup import ExceptionGroup


def test_hidden_group():
    __tracebackhide__ = True
    raise ExceptionGroup('group', [ValueError('bar')])
''',
    encoding='utf-8',
)

result = subprocess.run(
    [sys.executable, '-m', 'pytest', '-p', 'no:cacheprovider', '--tb=long', 'test_eg_hidden.py'],
    capture_output=True,
    text=True,
)
print(result.stdout)
print(result.stderr)
assert result.returncode == 3