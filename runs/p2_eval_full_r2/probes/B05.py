import pathlib
import subprocess
import sys
import textwrap

pathlib.Path('test_warns_match.py').write_text(textwrap.dedent('''
    import warnings

    import pytest


    def my_func(match='not forwarded'):
        warnings.warn('some warning', UserWarning)
        return match


    def test_warns_forwards_match_kwarg():
        result = pytest.warns(UserWarning, my_func, match='hello')
        assert result == 'not forwarded', result
'''))

result = subprocess.run(
    [sys.executable, '-m', 'pytest', '-p', 'no:cacheprovider', '-q', 'test_warns_match.py'],
    capture_output=True,
    text=True,
)
print(result.stdout)
print(result.stderr)
assert result.returncode == 0