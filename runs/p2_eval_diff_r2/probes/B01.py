import subprocess
import sys
import textwrap
from pathlib import Path

Path("broken_mod.py").write_text("raise ImportError('dependency is broken')\n", encoding="utf-8")
Path("test_it.py").write_text(
    textwrap.dedent(
        """
        import pytest

        def test_it():
            pytest.importorskip("broken_mod")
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
