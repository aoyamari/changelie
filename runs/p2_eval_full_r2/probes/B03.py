import pathlib
import subprocess
import sys
import textwrap

pathlib.Path('test_direct_param.py').write_text(textwrap.dedent('''
    import pytest


    @pytest.mark.parametrize('x', [1])
    def test_pseudo_fixture(x):
        pass
'''))

result = subprocess.run(
    [sys.executable, '-m', 'pytest', '-p', 'no:cacheprovider', '--fixtures-per-test', 'test_direct_param.py'],
    capture_output=True,
    text=True,
)
print(result.stdout)
print(result.stderr)
assert result.returncode == 0
assert 'fixtures used by test_pseudo_fixture' in result.stdout