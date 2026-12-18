import pathlib
import subprocess
import sys
import textwrap

pathlib.Path("test_fixturenames_order.py").write_text(
    textwrap.dedent(
        """
        import pytest

        @pytest.fixture
        def z():
            pass

        @pytest.fixture
        def x(z):
            pass

        @pytest.fixture
        def y():
            pass

        def test_fixturenames(request, x, y):
            print("fixturenames:", request.fixturenames)
            assert request.fixturenames == ["request", "x", "y", "z"], request.fixturenames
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
        "test_fixturenames_order.py",
    ],
    capture_output=True,
    text=True,
)
print(result.stdout)
print(result.stderr)
assert result.returncode == 0, result
assert "1 passed" in result.stdout
