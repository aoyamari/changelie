import pathlib, subprocess, sys
pathlib.Path("test_indirect_param.py").write_text("""import pytest

@pytest.fixture(params=[1, 2])
def fix(request):
    return request.param

@pytest.mark.parametrize('fix', [10], indirect=True)
def test_it(fix):
    assert fix == 10
""")
r = subprocess.run([sys.executable, "-m", "pytest", "-p", "no:cacheprovider", "-q"], capture_output=True, text=True)
print(r.stdout)
print(r.stderr)
assert r.returncode == 0, r.returncode
assert "1 passed" in r.stdout