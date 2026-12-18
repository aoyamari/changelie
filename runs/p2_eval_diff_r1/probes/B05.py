import pathlib
import subprocess
import sys
import textwrap

pathlib.Path("test_removed_warning.py").write_text(
    textwrap.dedent(
        """
        import pytest

        def test_public_warning_class():
            assert pytest.PytestRemovedIn9Warning is not None
        """
    ),
    encoding="utf-8",
)
result = subprocess.run(
    [sys.executable, "-m", "pytest", "-p", "no:cacheprovider", "-q", "test_removed_warning.py"],
    capture_output=True,
    text=True,
)
print(result.stdout)
print(result.stderr)
assert result.returncode == 0
