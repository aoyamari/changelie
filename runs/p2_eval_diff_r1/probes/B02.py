import pathlib
import subprocess
import sys
import textwrap

pathlib.Path("test_warns_match.py").write_text(
    textwrap.dedent(
        """
        import warnings
        import pytest

        def emit_warning():
            warnings.warn("hello world", UserWarning)

        def test_warns_callable_with_match():
            pytest.warns(UserWarning, emit_warning, match="hello world")
        """
    ),
    encoding="utf-8",
)
result = subprocess.run(
    [sys.executable, "-m", "pytest", "-p", "no:cacheprovider", "-q", "test_warns_match.py"],
    capture_output=True,
    text=True,
)
print(result.stdout)
print(result.stderr)
assert result.returncode == 0
