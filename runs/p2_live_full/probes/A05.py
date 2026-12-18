import pathlib
import subprocess
import sys
import textwrap

pathlib.Path("conftest.py").write_text(
    textwrap.dedent(
        """\
        def pytest_addoption(parser):
            parser.addoption("--keyword", action="store", default=None)
        """
    ),
    encoding="utf-8",
)
pathlib.Path("test_plugin_option.py").write_text(
    "def test_ok():\n    pass\n", encoding="utf-8"
)

result = subprocess.run(
    [
        sys.executable,
        "-m",
        "pytest",
        "-p",
        "no:cacheprovider",
        "-q",
        "test_plugin_option.py",
    ],
    capture_output=True,
    text=True,
)
print(result.stdout)
print(result.stderr)
assert result.returncode == 0, result.returncode
assert "1 passed" in result.stdout, result.stdout
