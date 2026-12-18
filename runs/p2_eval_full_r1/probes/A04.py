import subprocess
import sys
from pathlib import Path

root = Path.cwd()
(root / "pytest.ini").write_text("[pytest]\n", encoding="utf-8")
(root / "conftest.py").write_text(
    "import pytest\n\n@pytest.fixture\ndef root_fixture():\n    return 42\n",
    encoding="utf-8",
)
pkg = root / "pkg"
sub = pkg / "sub"
sub.mkdir(parents=True)
(pkg / "__init__.py").write_text("", encoding="utf-8")
(sub / "__init__.py").write_text("", encoding="utf-8")
(sub / "test_it.py").write_text(
    "def test_it(root_fixture):\n    assert root_fixture == 42\n",
    encoding="utf-8",
)
result = subprocess.run(
    [sys.executable, "-m", "pytest", "-p", "no:cacheprovider", "--pyargs", "pkg.sub.test_it"],
    capture_output=True,
    text=True,
)
print(result.stdout)
print(result.stderr)
assert result.returncode == 0, result
assert "1 passed" in result.stdout, result.stdout
