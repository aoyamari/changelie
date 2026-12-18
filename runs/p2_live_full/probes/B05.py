import subprocess
import sys
from pathlib import Path

Path('test_style.py').write_text('def test_ok():\n    pass\n', encoding='utf-8')

result = subprocess.run(
    [sys.executable, '-m', 'pytest', '-p', 'no:cacheprovider', '-o', 'console_output_style=fancy', 'test_style.py'],
    capture_output=True,
    text=True,
)
print(result.stdout)
print(result.stderr)
assert result.returncode == 0, result.stdout
assert '1 passed' in result.stdout