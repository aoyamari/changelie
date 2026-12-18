import pathlib, subprocess, sys
pathlib.Path("test_trailing_comma.py").write_text("""import pytest

@pytest.mark.parametrize('arg,', [(1,), (2,)])
def test_it(arg):
    assert isinstance(arg, tuple)
""")
r = subprocess.run([sys.executable, "-m", "pytest", "-p", "no:cacheprovider", "-q"], capture_output=True, text=True)
print(r.stdout)
print(r.stderr)
assert r.returncode == 0, r.returncode
assert "2 passed" in r.stdout