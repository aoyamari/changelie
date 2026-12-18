import pathlib
import subprocess
import sys
import textwrap

pathlib.Path("helper_raises_import_error.py").write_text(
    "raise ImportError('helper is broken')\n", encoding="utf-8"
)
pathlib.Path("test_importorskip.py").write_text(
    textwrap.dedent(
        """
        import pytest

        def test_importorskip_on_import_error():
            pytest.importorskip("helper_raises_import_error")
        """
    ),
    encoding="utf-8",
)
result = subprocess.run(
    [sys.executable, "-m", "pytest", "-p", "no:cacheprovider", "-q", "test_importorskip.py"],
    capture_output=True,
    text=True,
)
print(result.stdout)
print(result.stderr)
assert result.returncode == 0
