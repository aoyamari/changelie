import os
import subprocess
import sys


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


result = run("--version", "-V")
assert result.returncode == 0, result.returncode
assert result.stdout.startswith("pytest "), result.stdout
assert "This is pytest version" not in result.stdout, result.stdout
