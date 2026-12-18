import os
import subprocess
import sys
from pathlib import Path


def run(*args):
    env = dict(os.environ)
    env.pop("PYTEST_ADDOPTS", None)
    result = subprocess.run(
        [sys.executable, "-m", "pytest", "-p", "no:cacheprovider", *args],
        capture_output=True,
        text=True,
        env=env,
    )
    print("STDOUT:", result.stdout)
    print("STDERR:", result.stderr)
    return result


Path("pytest.ini").write_text("[pytest]\naddopts = -o minversion=999\n", encoding="utf-8")
Path("test_ok.py").write_text("def test_ok():\n    assert True\n", encoding="utf-8")

result = run("-q")
assert result.returncode == 0, result.returncode
