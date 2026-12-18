import pathlib
import subprocess
import sys

pathlib.Path("conftest.py").write_text("")
pathlib.Path("test_ok.py").write_text("def test_ok():\n    assert True\n")

result = subprocess.run(
    [sys.executable, "-m", "pytest", "-p", "no:cacheprovider", "-p", "no:conftest.py", "-q"],
    capture_output=True,
    text=True,
)
print(result.stdout)
print(result.stderr)
assert result.returncode == 0, result
assert "1 passed" in result.stdout
