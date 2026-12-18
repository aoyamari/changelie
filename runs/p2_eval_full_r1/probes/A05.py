import subprocess
import sys
from pathlib import Path

root = Path.cwd()
(root / "conftest.py").write_text(
    "def pytest_report_header(config, startdir):\n    return ''\n",
    encoding="utf-8",
)
(root / "test_ok.py").write_text("def test_ok():\n    assert True\n", encoding="utf-8")
result = subprocess.run(
    [sys.executable, "-m", "pytest", "-p", "no:cacheprovider", "-W", "ignore", "-q"],
    capture_output=True,
    text=True,
)
print(result.stdout)
print(result.stderr)
assert result.returncode == 0, result
assert "1 passed" in result.stdout, result.stdout
