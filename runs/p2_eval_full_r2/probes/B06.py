import pathlib
import subprocess
import sys
import textwrap

pathlib.Path('test_static_mark.py').write_text(textwrap.dedent('''
    import pytest


    class TestClass:
        @pytest.mark.parametrize('value', [1, 2])
        @staticmethod
        def test_static(value):
            assert value in (1, 2)
'''))

result = subprocess.run(
    [sys.executable, '-m', 'pytest', '-p', 'no:cacheprovider', '--collect-only', '-q', 'test_static_mark.py'],
    capture_output=True,
    text=True,
)
print(result.stdout)
print(result.stderr)
node_lines = [line for line in result.stdout.splitlines() if '::test_static' in line]
assert len(node_lines) <= 1, node_lines