# Upstream regression test for #14591 (testing/python/fixtures.py, PR #14597), as a standalone probe.
import subprocess, sys, textwrap, pathlib
pathlib.Path("test_fix.py").write_text(textwrap.dedent('''
    import pytest

    @pytest.fixture(params=["a"])
    def fixt(request):
        return request.param * 2

    def test_fixt(fixt):
        assert fixt == "aa"

    @pytest.mark.parametrize("fixt", ['b'], indirect=True)
    def test_indirect(fixt):
        assert fixt == "bb"
'''))
r = subprocess.run([sys.executable, "-m", "pytest", "-p", "no:cacheprovider", "-q", "test_fix.py"], capture_output=True, text=True)
print(r.stdout[-1500:])
assert r.returncode == 0 and "2 passed" in r.stdout, "expected 2 passed"
