import subprocess
import sys
from pathlib import Path

root = Path.cwd()
sdk = root / "sdk"
sdk.mkdir()
tests = root / "tests" / "sdk"
inner = tests / "inner"
inner.mkdir(parents=True)
(tests / "conftest.py").write_text(
    "import pytest\n\n@pytest.fixture(autouse=True)\ndef outer():\n    yield\n",
    encoding="utf-8",
)
(inner / "conftest.py").write_text(
    "import pytest\n\n@pytest.fixture\ndef inner_fix():\n    return 1\n",
    encoding="utf-8",
)
(tests / "test_outer.py").write_text(
    "def test_outer(inner_fix):\n    assert inner_fix == 1\n",
    encoding="utf-8",
)
result = subprocess.run(
    [sys.executable, "-m", "pytest", "-p", "no:cacheprovider", "--rootdir", str(sdk)],
    capture_output=True,
    text=True,
)
print(result.stdout)
print(result.stderr)
assert result.returncode == 0, result
assert "1 passed" in result.stdout, result.stdout
