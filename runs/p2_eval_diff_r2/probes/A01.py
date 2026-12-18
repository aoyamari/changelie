import os
import subprocess
import sys
import textwrap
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


Path("mymod.py").write_text("raise ImportError('boom')", encoding="utf-8")
Path("test_it.py").write_text(
    textwrap.dedent(
        """
        import pytest

        def test_it():
            pytest.importorskip("mymod")
        """
    ),
    encoding="utf-8",
)
result = run("-q")
assert result.returncode == 0, result.returncode