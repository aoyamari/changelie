import subprocess
import sys
import textwrap
from pathlib import Path

Path("test_indirect.py").write_text(
    textwrap.dedent(
        """
        import pytest

        @pytest.fixture(params=[1, 2])
        def x(request):
            return request.param

        @pytest.mark.parametrize("x", [10], indirect=True)
        def test_x(x):
            assert x == 10
        """
    ),
    encoding="utf-8",
)
result = subprocess.run(
    [sys.executable, "-m", "pytest", "-p", "no:cacheprovider", "-q"],
    capture_output=True,
    text=True,
)
print(result.stdout)
print(result.stderr)
assert result.returncode == 0, f"returncode={result.returncode}"
assert "1 passed" in result.stdout
