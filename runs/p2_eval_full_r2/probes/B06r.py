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
# MarkDecorator unwraps staticmethod in both versions, so both collect 2 nodes.
assert len(node_lines) == 2, node_lines
assert any(line.endswith('[1]') for line in node_lines), node_lines
assert any(line.endswith('[2]') for line in node_lines), node_lines
assert result.returncode == 0, result.returncode
