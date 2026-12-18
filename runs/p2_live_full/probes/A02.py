import pathlib
import subprocess
import sys
import textwrap

pathlib.Path("test_pytester_matchreport.py").write_text(
    textwrap.dedent(
        '''\
        def test_matchreport_with_param(pytester):
            pytester.makepyfile(test_inner="""
                import pytest

                @pytest.mark.parametrize("x", [1, 2])
                def test_x(x):
                    pass
            """)
            rec = pytester.inline_run()
            rep = rec.matchreport("test_x[1]")
            assert rep.nodeid.endswith("test_x[1]")
        '''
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
        "-p",
        "pytester",
        "-q",
        "test_pytester_matchreport.py",
    ],
    capture_output=True,
    text=True,
)
print(result.stdout)
print(result.stderr)
assert result.returncode == 0, result.returncode
