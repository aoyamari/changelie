import pathlib, subprocess, sys
pathlib.Path("pytest.ini").write_text("""[pytest]
addopts = --strict-markers
""")
pathlib.Path("test_it.py").write_text("""import pytest

@pytest.mark.some_unknown_mark
def test_it():
    assert True
""")
r = subprocess.run([sys.executable, "-m", "pytest", "-p", "no:cacheprovider", "-q"], capture_output=True, text=True)
print(r.stdout)
print(r.stderr)
assert r.returncode == 0, r.returncode
assert "1 passed" in r.stdout