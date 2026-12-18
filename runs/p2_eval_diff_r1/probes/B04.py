import pathlib
import subprocess
import sys
import textwrap

pathlib.Path("test_marked_fixture.py").write_text(
    textwrap.dedent(
        """
        import pytest

        @pytest.mark.usefixtures("tmp_path")
        @pytest.fixture
        def foo():
            return 1

        def test_foo(foo):
            assert foo == 1
        """
    ),
    encoding="utf-8",
)
result = subprocess.run(
    [sys.executable, "-m", "pytest", "-p", "no:cacheprovider", "-q", "-W", "ignore", "test_marked_fixture.py"],
    capture_output=True,
    text=True,
)
print(result.stdout)
print(result.stderr)
assert result.returncode == 0
