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


Path("conftest.py").write_text("raise RuntimeError('conftest boom')", encoding="utf-8")
result = run("--version", "-V")
assert result.returncode == 0, result.returncode