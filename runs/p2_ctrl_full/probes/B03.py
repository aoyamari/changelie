import pathlib
import subprocess
import sys

pathlib.Path('test_approx_mapping.py').write_text(
    '''from pytest import approx

def test_mapping_order():
    actual = {'b': 2, 'a': 100}
    expected = {'a': 1, 'b': 2}
    assert actual == approx(expected)
''',
    encoding='utf-8',
)

result = subprocess.run(
    [sys.executable, '-m', 'pytest', '-p', 'no:cacheprovider', '-q', 'test_approx_mapping.py'],
    capture_output=True,
    text=True,
)
print(result.stdout)
print(result.stderr)
assert result.returncode == 1
assert 'Mismatched elements: 2 / 2' in result.stdout