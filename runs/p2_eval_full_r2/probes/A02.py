import os
import subprocess
import sys
import textwrap
from pathlib import Path

root = Path.cwd()
root.joinpath("pytest.ini").write_text(
    textwrap.dedent(
        """
        [pytest]
        """
    ),
    encoding="utf-8",
)
root.joinpath("conftest.py").write_text(
    textwrap.dedent(
        """
        import pytest

        @pytest.fixture
        def root_fix():
            return 42
        """
    ),
    encoding="utf-8",
)
pkg = root / "src" / "pkg"
pkg.mkdir(parents=True)
pkg.joinpath("__init__.py").write_text("", encoding="utf-8")
pkg.joinpath("test_it.py").write_text(
    textwrap.dedent(
        """
        def test_it(root_fix):
            assert root_fix == 42
        """
    ),
    encoding="utf-8",
)
env = os.environ.copy()
pythonpath = str(root / "src")
if env.get("PYTHONPATH"):
    pythonpath = pythonpath + os.pathsep + env["PYTHONPATH"]
env["PYTHONPATH"] = pythonpath
result = subprocess.run(
    [
        sys.executable,
        "-m",
        "pytest",
        "-p",
        "no:cacheprovider",
        "--pyargs",
        "pkg.test_it",
    ],
    capture_output=True,
    text=True,
    cwd=root,
    env=env,
)
print(result.stdout)
print(result.stderr)
assert result.returncode == 0, f"returncode={result.returncode}"
assert "1 passed" in result.stdout
