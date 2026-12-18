# Upstream regression test for #14608 (testing/test_conftest.py, PR #14622), as a standalone probe.
import subprocess, sys, textwrap, pathlib
pathlib.Path("tests").mkdir()
pathlib.Path("tests/conftest.py").write_text(textwrap.dedent('''
    def pytest_addoption(parser):
        parser.addoption("--db-url")
'''))
pathlib.Path("test_it.py").write_text(textwrap.dedent('''
    def test_it(request):
        assert request.config.getoption("--db-url") == "scheme://host/db"
'''))
r = subprocess.run([sys.executable, "-m", "pytest", "-p", "no:cacheprovider", "--db-url", "scheme://host/db"], capture_output=True, text=True)
print(r.stdout[-1500:], r.stderr[-1500:])
assert r.returncode == 0 and "1 passed" in r.stdout, "expected exit 0, 1 passed"
