import pathlib
import subprocess
import sys
import textwrap

pathlib.Path('bad_module.py').write_text('raise ImportError()')
pathlib.Path('test_importorskip.py').write_text(textwrap.dedent('''
    import pytest

    def test_it():
        pytest.importorskip('bad_module')
        assert False
'''))

result = subprocess.run(
    [sys.executable, '-m', 'pytest', '-p', 'no:cacheprovider', 'test_importorskip.py'],
    capture_output=True,
    text=True,
)
print(result.stdout)
print(result.stderr)
assert result.returncode == 0
assert '1 skipped' in result.stdout