import subprocess
import sys
import textwrap
from pathlib import Path

Path("test_it.py").write_text(
    textwrap.dedent(
        """
        import pytest

        @pytest.fixture
        @pytest.mark.usefixtures("tmp_path")
        def foo():
            return 1

        def test_it(foo):
            assert foo == 1
        """
    ),
    encoding="utf-8",
)

result = subprocess.run(
    [sys.executable, "-m", "pytest", "-p", "no:cacheprovider", "-q", "-W", "default"],
    capture_output=True,
    text=True,
)
print(result.stdout)
print(result.stderr)
assert result.returncode == 0, f"expected success, got {result.returncode}"
