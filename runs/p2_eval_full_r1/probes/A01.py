import subprocess
import sys
from pathlib import Path

root = Path.cwd()
(root / "pytest.ini").write_text("[pytest]\naddopts = --strict-markers\n", encoding="utf-8")
(root / "test_unknown_marker.py").write_text(
    "import pytest\n\n@pytest.mark.not_registered_marker\ndef test_it():\n    assert True\n",
    encoding="utf-8",
)
result = subprocess.run(
    [sys.executable, "-m", "pytest", "-p", "no:cacheprovider"],
    capture_output=True,
    text=True,
)
print(result.stdout)
print(result.stderr)
assert result.returncode == 0, result
assert "1 passed" in result.stdout, result.stdout
