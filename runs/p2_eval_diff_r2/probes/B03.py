import subprocess
import sys
import textwrap
from pathlib import Path

Path("test_it.py").write_text(
    textwrap.dedent(
        """
        import warnings
        import pytest

        def emit():
            warnings.warn("hello", UserWarning)

        def test_it():
            pytest.warns(UserWarning, emit, match="hello")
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
assert result.returncode == 0, f"expected success, got {result.returncode}"
