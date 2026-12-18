import pathlib
import subprocess
import sys
import textwrap

pathlib.Path("test_fixture_order.py").write_text(
    textwrap.dedent(
        """
        import pytest

        order = []

        @pytest.fixture(scope="session")
        def s1():
            order.append("s1")

        @pytest.fixture(scope="session")
        def fac():
            order.append("fac")

        @pytest.fixture
        def dep(fac):
            pass

        @pytest.fixture
        def f1(dep):
            pass

        def test_order(f1, s1):
            assert order == ["s1", "fac"]
        """
    ),
    encoding="utf-8",
)
result = subprocess.run(
    [sys.executable, "-m", "pytest", "-p", "no:cacheprovider", "-q", "test_fixture_order.py"],
    capture_output=True,
    text=True,
)
print(result.stdout)
print(result.stderr)
assert result.returncode == 0
