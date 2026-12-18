import pathlib, subprocess, sys
pathlib.Path("test_marked_fixture.py").write_text("""import pytest

@pytest.fixture
@pytest.mark.parametrize('value', [1])
def marked_fixture(value):
    return value

def test_it(marked_fixture):
    assert marked_fixture == 1
""")
r = subprocess.run([sys.executable, "-m", "pytest", "-p", "no:cacheprovider", "-W", "ignore", "-q"], capture_output=True, text=True)
print(r.stdout)
print(r.stderr)
assert r.returncode == 0, r.returncode
assert "1 passed" in r.stdout