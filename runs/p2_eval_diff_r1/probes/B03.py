import pathlib
import subprocess
import sys
import textwrap

pathlib.Path("test_teardown_getfixturevalue.py").write_text(
    textwrap.dedent(
        """
        import pytest

        @pytest.fixture
        def fix(request):
            yield
            request.getfixturevalue("tmp_path")

        def test_it(fix):
            pass
        """
    ),
    encoding="utf-8",
)
result = subprocess.run(
    [sys.executable, "-m", "pytest", "-p", "no:cacheprovider", "-q", "test_teardown_getfixturevalue.py"],
    capture_output=True,
    text=True,
)
print(result.stdout)
print(result.stderr)
assert result.returncode == 0
