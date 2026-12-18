import pathlib, subprocess, sys
pathlib.Path("test_warns_match.py").write_text("""import warnings
import pytest

def test_warns_match_with_callable():
    def emit():
        warnings.warn('hello', UserWarning)
    assert pytest.warns(UserWarning, emit, match='hello') is None
""")
r = subprocess.run([sys.executable, "-m", "pytest", "-p", "no:cacheprovider", "-q"], capture_output=True, text=True)
print(r.stdout)
print(r.stderr)
assert r.returncode == 0, r.returncode
assert "1 passed" in r.stdout