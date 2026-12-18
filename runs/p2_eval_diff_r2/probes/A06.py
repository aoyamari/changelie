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


Path("pytest.ini").write_text(
    """
[pytest]
addopts = --strict-markers
""",
    encoding="utf-8",
)
Path("test_s.py").write_text(
    textwrap.dedent(
        """
        import pytest

        @pytest.mark.unregistered_marker_xyz
        def test_a():
            pass
        """
    ),
    encoding="utf-8",
)
result = run("-q")
assert result.returncode == 0, result.returncode