import pathlib
import subprocess
import sys

pathlib.Path("myconfig.txt").write_text("", encoding="utf-8")
pathlib.Path("test_config_file.py").write_text(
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
        "-c",
        "myconfig.txt",
        "test_config_file.py",
    ],
    capture_output=True,
    text=True,
)
print(result.stdout)
print(result.stderr)
assert result.returncode == 0, result.returncode
assert "1 passed" in result.stdout, result.stdout
