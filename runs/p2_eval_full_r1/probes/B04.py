import pathlib
import subprocess
import sys

pathlib.Path("test_trivial_pass.py").write_text(
    "def test_ok():\n    assert True\n", encoding="utf-8"
)

result = subprocess.run(
    [
        sys.executable,
        "-m",
        "pytest",
        "-p",
        "no:cacheprovider",
        "-q",
        "-W",
        "error::pytest.PytestRemovedIn9Warning",
        "test_trivial_pass.py",
    ],
    capture_output=True,
    text=True,
)
print(result.stdout)
print(result.stderr)
assert result.returncode == 0, result
assert "1 passed" in result.stdout
