import pathlib
import subprocess
import sys
import textwrap

pathlib.Path("test_warns_func_match.py").write_text(
    textwrap.dedent(
        """
        import warnings

        import pytest

        def emit_warning():
            warnings.warn("hello warning")
            return 42

        def test_warns_function_with_match():
            assert pytest.warns(UserWarning, emit_warning, match="hello warning") == 42
        """
    ),
    encoding="utf-8",
)

result = subprocess.run(
    [
        sys.executable,
        "-m",
        "pytest",
        "-p",
        "no:cacheprovider",
        "-q",
        "-W",
        "always::UserWarning",
        "test_warns_func_match.py",
    ],
    capture_output=True,
    text=True,
)
print(result.stdout)
print(result.stderr)
assert result.returncode == 0, result
assert "1 passed" in result.stdout
