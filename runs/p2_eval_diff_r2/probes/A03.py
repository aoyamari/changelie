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


Path("test_marks.py").write_text(
    textwrap.dedent(
        """
        import pytest

        @pytest.mark.usefixtures("tmp_path")
        @pytest.fixture
        def foo():
            return 1

        def test_it(foo):
            assert foo == 1
        """
    ),
    encoding="utf-8",
)
result = run("-q", "-W", "default::DeprecationWarning")
assert result.returncode == 0, result.returncode