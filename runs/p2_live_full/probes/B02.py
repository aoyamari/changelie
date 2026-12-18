import subprocess
import sys
import textwrap
from pathlib import Path

Path('test_approx_none.py').write_text(
    textwrap.dedent("""
        import pytest

        def test_mapping_with_none():
            actual = {'a': None, 'b': 1.0}
            assert actual == pytest.approx({'a': None, 'b': 1.0}, rel=0.1)
    """).lstrip(),
    encoding='utf-8',
)

result = subprocess.run(
    [sys.executable, '-m', 'pytest', '-p', 'no:cacheprovider', '-q', 'test_approx_none.py'],
    capture_output=True,
    text=True,
)
print(result.stdout)
print(result.stderr)
assert result.returncode == 0, result.stdout