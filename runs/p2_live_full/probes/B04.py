import subprocess
import sys
import textwrap
from pathlib import Path

Path('test_positional.py').write_text(
    textwrap.dedent("""
        import pytest

        @pytest.fixture
        def x(request):
            return request.param

        @pytest.mark.parametrize('x', [1], True)
        def test_it(x):
            assert x == 1
    """).lstrip(),
    encoding='utf-8',
)

result = subprocess.run(
    [sys.executable, '-m', 'pytest', '-p', 'no:cacheprovider', '-q', 'test_positional.py'],
    capture_output=True,
    text=True,
)
print(result.stdout)
print(result.stderr)
assert result.returncode == 0, result.stdout
assert '1 passed' in result.stdout