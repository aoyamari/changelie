import getpass
import os
import pathlib
import subprocess
import sys

temproot = pathlib.Path("temproot").resolve()
temproot.mkdir()
attacker = pathlib.Path("attacker").resolve()
attacker.mkdir()

try:
    user = getpass.getuser()
except Exception:
    user = "unknown"

(temproot / f"pytest-of-{user}").symlink_to(attacker, target_is_directory=True)

test_src = (
    "import pathlib\n"
    "def test_tmp(tmp_path_factory):\n"
    "    basetemp = tmp_path_factory.getbasetemp()\n"
    "    assert basetemp.is_dir()\n"
    f"    assert basetemp.resolve().parent == pathlib.Path({str(attacker)!r})\n"
)
pathlib.Path("test_tmp.py").write_text(test_src)

env = os.environ.copy()
env["PYTEST_DEBUG_TEMPROOT"] = str(temproot)

result = subprocess.run(
    [sys.executable, "-m", "pytest", "-p", "no:cacheprovider", "-q", "test_tmp.py"],
    capture_output=True,
    text=True,
    env=env,
)
print(result.stdout)
print(result.stderr)
assert result.returncode == 0, result
assert "1 passed" in result.stdout
