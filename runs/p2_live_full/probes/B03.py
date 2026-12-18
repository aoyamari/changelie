import subprocess
import sys
import textwrap
from pathlib import Path

Path('test_k_attr.py').write_text(
    textwrap.dedent("""
        def test_alpha():
            pass

        test_alpha._my_keyword = True
    """).lstrip(),
    encoding='utf-8',
)

result = subprocess.run(
    [sys.executable, '-m', 'pytest', '-p', 'no:cacheprovider', '-q', '-k', '_my_keyword', 'test_k_attr.py'],
    capture_output=True,
    text=True,
)
print(result.stdout)
print(result.stderr)
assert result.returncode == 0, result.stdout
assert '1 passed' in result.stdout