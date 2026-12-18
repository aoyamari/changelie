import subprocess
import sys
from pathlib import Path

root = Path.cwd()
(root / "test_failing.py").write_text(
    "def test_failing():\n    assert False\n", encoding="utf-8"
)
result = subprocess.run(
    [sys.executable, "-m", "pytest", "-p", "no:cacheprovider", "-V"],
    capture_output=True,
    text=True,
)
print(result.stdout)
print(result.stderr)
assert result.returncode == 1, result
assert "1 failed" in result.stdout, result.stdout
