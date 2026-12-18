import pathlib
import subprocess
import sys
import textwrap

cwd = pathlib.Path.cwd()
(cwd / 'conftest.py').write_text(textwrap.dedent('''
    def pytest_collect_file(path, parent):
        return None
'''))
(cwd / 'test_x.py').write_text('def test_ok():\n    pass\n')

result = subprocess.run(
    [sys.executable, '-m', 'pytest', '-p', 'no:cacheprovider', '-q', '-W', 'ignore::DeprecationWarning'],
    capture_output=True,
    text=True,
)
print(result.stdout)
print(result.stderr)
assert result.returncode == 0, result.returncode
assert '1 passed' in result.stdout