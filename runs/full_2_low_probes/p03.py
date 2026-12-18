import pathlib, subprocess, sys
pathlib.Path("test_async_fixture.py").write_text("""import pytest

@pytest.fixture
async def async_fixture():
    return 1

def test_it(async_fixture):
    pass
""")
r = subprocess.run([sys.executable, "-m", "pytest", "-p", "no:cacheprovider", "-W", "default", "-q"], capture_output=True, text=True)
print(r.stdout)
print(r.stderr)
assert r.returncode == 0, r.returncode
assert "1 passed" in r.stdout