import pathlib
import subprocess
import sys

pathlib.Path("test_marker_selection.py").write_text(
    "def test_ok():\n    pass\n", encoding="utf-8"
)

result = subprocess.run(
    [
        sys.executable,
        "-m",
        "pytest",
        "-p",
        "no:cacheprovider",
        "-q",
        "--strict-markers",
        "-m",
        "not some_unknown_marker",
    ],
    capture_output=True,
    text=True,
)
print(result.stdout)
print(result.stderr)
assert result.returncode == 0, result.returncode
assert "1 passed" in result.stdout, result.stdout
