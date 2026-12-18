import pathlib, subprocess, sys
pathlib.Path("badmod.py").write_text("raise ImportError('boom')")
pathlib.Path("test_it.py").write_text("""import pytest

def test_it():
    pytest.importorskip('badmod')
""")
r = subprocess.run([sys.executable, "-m", "pytest", "-p", "no:cacheprovider", "-q"], capture_output=True, text=True)
print(r.stdout)
print(r.stderr)
assert r.returncode == 0, r.returncode
assert "1 skipped" in r.stdout