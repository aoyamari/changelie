import pathlib, subprocess, sys
pathlib.Path("conftest.py").write_text("""import pytest

@pytest.fixture
def shared_fixture():
    return 'shared'
""")
pkg = pathlib.Path("pkg")
pkg.mkdir()
(pkg / "__init__.py").write_text("")
(pkg / "test_it.py").write_text("""def test_it(shared_fixture):
    assert shared_fixture == 'shared'
""")
r = subprocess.run([sys.executable, "-m", "pytest", "-p", "no:cacheprovider", "--pyargs", "pkg.test_it", "-q"], capture_output=True, text=True)
print(r.stdout)
print(r.stderr)
assert r.returncode == 0, r.returncode
assert "1 passed" in r.stdout