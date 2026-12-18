import pathlib
import subprocess
import sys
import textwrap

pathlib.Path("test_mark_keyword.py").write_text(
    textwrap.dedent(
        """\
        def test_one():
            pass


        test_one._slow = True


        def test_two():
            pass
        """
    ),
    encoding="utf-8",
)

result = subprocess.run(
    [sys.executable, "-m", "pytest", "-p", "no:cacheprovider", "-q", "-k", "_slow"],
    capture_output=True,
    text=True,
)
print(result.stdout)
print(result.stderr)
assert result.returncode == 0, result.returncode
assert "1 passed" in result.stdout, result.stdout
assert "1 deselected" in result.stdout, result.stdout
