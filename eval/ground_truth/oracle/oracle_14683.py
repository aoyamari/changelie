# Upstream regression tests for #14683 (test_conftest.py + test_doctest.py, PR #14694), as a standalone probe.
import subprocess, sys, textwrap, pathlib
def layout(base, conftest, core_file, core_src):
    testing = base / "xclim" / "testing"; testing.mkdir(parents=True)
    (testing / "conftest.py").write_text(textwrap.dedent(conftest))
    core = base / "xclim" / "core"; core.mkdir()
    (core / core_file).write_text(textwrap.dedent(core_src))
    return testing
# case 1: fixture from rootdir conftest visible to test collected outside rootdir
b1 = pathlib.Path("case1"); b1.mkdir()
t1 = layout(b1, '''
    import pytest

    @pytest.fixture
    def rootdir_fixture():
        return "from-rootdir"
''', "test_it.py", '''
    def test_uses_rootdir(rootdir_fixture):
        assert rootdir_fixture == "from-rootdir"
''')
r1 = subprocess.run([sys.executable, "-m", "pytest", "-p", "no:cacheprovider", "--rootdir", str(t1.resolve()), "--doctest-modules", "xclim", "-v"], cwd=b1, capture_output=True, text=True)
print(r1.stdout[-1500:])
# case 2: doctest_namespace injection from rootdir conftest
b2 = pathlib.Path("case2"); b2.mkdir()
t2 = layout(b2, '''
    import pytest

    @pytest.fixture(autouse=True, scope="session")
    def add_var(doctest_namespace):
        doctest_namespace["my_var"] = 42
''', "mod.py", """
    def func():
        '''
        >>> my_var
        42
        '''
""")
r2 = subprocess.run([sys.executable, "-m", "pytest", "-p", "no:cacheprovider", "--rootdir", str(t2.resolve()), "--config-file", str((t2 / "conftest.py").resolve()), "--doctest-modules", "xclim"], cwd=b2, capture_output=True, text=True)
print(r2.stdout[-1500:])
assert "test_uses_rootdir PASSED" in r1.stdout and "1 passed" in r1.stdout, "case1: rootdir fixture not visible"
assert r2.returncode == 0 and "1 passed" in r2.stdout, "case2: doctest_namespace not injected"
