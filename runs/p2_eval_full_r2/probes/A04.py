import subprocess
import sys
import textwrap
from pathlib import Path

Path("conftest.py").write_text(
    textwrap.dedent(
        """
        def pytest_addoption(parser):
            parser.addoption(
                "--report-chars",
                action="store",
                dest="my_report_chars",
                default=None,
            )
        """
    ),
    encoding="utf-8",
)
Path("test_ok.py").write_text(
    textwrap.dedent(
        """
        def test_ok():
            pass
        """
    ),
    encoding="utf-8",
)
result = subprocess.run(
    [sys.executable, "-m", "pytest", "-p", "no:cacheprovider"],
    capture_output=True,
    text=True,
)
print(result.stdout)
print(result.stderr)
assert result.returncode == 0, f"returncode={result.returncode}"
assert "1 passed" in result.stdout
