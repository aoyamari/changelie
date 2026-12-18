import subprocess
import sys
import textwrap
from pathlib import Path

Path('test_weird.py').write_text(
    textwrap.dedent("""
        def _make():
            def test_foo():
                assert 0
            return test_foo

        locals()['test_foo[name]'] = _make()
    """).lstrip(),
    encoding='utf-8',
)


def run(*args):
    return subprocess.run(
        [sys.executable, '-m', 'pytest', *args], capture_output=True, text=True
    )


first = run('test_weird.py')
print(first.stdout)
print(first.stderr)
assert first.returncode == 1

second = run('--lf', 'test_weird.py')
print(second.stdout)
print(second.stderr)
assert 'rerun previous 1 failure' in second.stdout
assert second.returncode == 1