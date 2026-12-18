import pathlib
import subprocess
import sys
import textwrap

pathlib.Path("module_with_import_error.py").write_text(
    "raise ImportError('broken dependency')\n", encoding="utf-8"
)
pathlib.Path("test_importorskip.py").write_text(
    textwrap.dedent(
        """
        import pytest

        def test_uses_importorskip():
            pytest.importorskip("module_with_import_error")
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
        "test_importorskip.py",
    ],
    capture_output=True,
    text=True,
)
print(result.stdout)
print(result.stderr)
assert result.returncode == 0, result
assert "1 skipped" in result.stdout
