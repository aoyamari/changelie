"""Offline smoke tests: no API calls. Probe-execution tests skip when the release venvs are absent."""

import subprocess
import sys

import pytest

from changelie import verifier
from changelie.cli import SAFE
from changelie.config import find_leaks
from changelie.pipeline import parse_probes, quote_ok


@pytest.mark.parametrize("src", [
    "import pytest\nassert pytest.approx(1.0) == 1.0\n",
    "import os, json, subprocess, sys\nfrom pytest import approx\n",
    "import pytest\ngetattr(pytest, 'approx')\nimport importlib\nimportlib.import_module('json')\n",
])
def test_ast_allows_public_pytest_and_stdlib(src):
    assert verifier.ast_check(src) == []


@pytest.mark.parametrize("src, needle", [
    ("import _pytest.nodes\n", "import _pytest.nodes"),
    ("from _pytest import nodes\n", "from _pytest import"),
    ("import pytest.python\n", "import pytest.python"),
    ("from pytest import _private\n", "from pytest import _private"),
    ("import pytest\npytest._version\n", "pytest._version"),
    ("import requests\n", "import requests"),
    ("from . import x\n", "from  import"),
    ("exec('import _pytest')\n", "string mentions importing _pytest"),
    ("def f(:\n", "syntax error"),
    ("m = __import__('_pytest.nodes')\n", "dynamic access"),
    ("import importlib\nimportlib.import_module('requests')\n", "dynamic access"),
    ("import pytest\ngetattr(pytest, '_version')\n", "dynamic access"),
])
def test_ast_rejects(src, needle):
    viol = verifier.ast_check(src)
    assert viol and any(needle in v for v in viol), viol


DOC = """Fixed ``pytest.approx`` when comparing   nested
containers with a relative tolerance.  Other text."""


def test_quote_verification():
    assert quote_ok("Fixed `pytest.approx` when comparing nested containers", DOC)  # whitespace + ``/` normalised
    assert quote_ok("Fixed pytest.approx ... comparing nested containers with", DOC) is False  # `` dropped => no match
    assert quote_ok("when comparing nested ... a relative tolerance", DOC)
    assert not quote_ok("approx now raises TypeError for None", DOC)  # invented quote
    assert not quote_ok("nested", DOC)  # too short to count
    assert not quote_ok("", DOC)


def test_parse_probes_strips_fence():
    assert parse_probes('```json\n{"probes": [{"id": "x"}]}\n```') == [{"id": "x"}]


def test_leak_guard_patterns():
    pats = [r"\b9\.2\.0\b", r"\b14608\b"]
    assert find_leaks("released in 9.2.0", pats) == [r"\b9\.2\.0\b"]
    assert find_leaks("9.2.01 and 114608", pats) == []


@pytest.mark.parametrize("v, ok", [("9.2.0", True), ("c-f36b07a43p1", True), ("run_1", True),
                                   ("../x", False), ("a/b", False), (".hidden", False), ("a b", False), ("", False)])
def test_cli_name_validation(v, ok):
    assert bool(SAFE.fullmatch(v)) is ok


def test_cli_help():
    r = subprocess.run([sys.executable, "-m", "changelie.cli", "--help"], capture_output=True, text=True)
    assert r.returncode == 0 and "run" in r.stdout and "report" in r.stdout


def test_cli_rejects_path_version():
    r = subprocess.run([sys.executable, "-m", "changelie.cli", "run", "pytest", "../etc", "9.2.0"],
                       capture_output=True, text=True)
    assert r.returncode == 2 and "invalid version" in r.stderr


VENV = verifier.VENVS / "venv-9.2.0" / "bin" / "python"
needs_venv = pytest.mark.skipif(not VENV.exists(), reason="release venv not built (run `changelie run` once)")


@needs_venv
def test_probe_isolation():
    src = ("import os, socket\n"
           "assert 'SUBQ_API_KEY' not in os.environ\n"
           "assert os.getcwd().endswith('/work') and os.environ['HOME'] in os.getcwd()\n"
           "if verifier_unshare:\n"
           "    try:\n"
           "        socket.create_connection(('1.1.1.1', 80), 2); raise SystemExit('network reachable')\n"
           "    except OSError:\n"
           "        pass\n"
           "for d in masked:\n"
           "    assert os.listdir(d) == [], d\n")
    src = f"verifier_unshare = {verifier.UNSHARE}\nmasked = {verifier.MASK_DIRS if verifier.MASK else []!r}\n" + src
    src += f"for f in {verifier.MASK_FILES if verifier.MASK else []!r}:\n    assert open(f).read() == '', f\n"
    r = verifier.run_probe(src, "9.2.0")
    assert r["rc"] == 0, r


@needs_venv
def test_probe_timeout_kills_children(monkeypatch):
    monkeypatch.setattr(verifier, "TIMEOUT", 2)
    r = verifier.run_probe("import subprocess, time\nsubprocess.Popen(['sleep', '77'])\ntime.sleep(60)\n", "9.2.0")
    assert r["rc"] == "timeout"
    assert subprocess.run(["pgrep", "-f", "sleep 77"], capture_output=True).returncode == 1


@needs_venv
def test_verify_same_behavior():
    r = verifier.verify("import pytest\nassert pytest.approx(1.0) == 1.0\n", "9.2.0", "9.2.0", n=2)
    assert r["verdict"] == "same_behavior"


def test_replay_tail_picks_error_and_summary():
    from changelie.cli import _tail
    r = {"stdout": "x\nE       TypeError: bad thing\n<repo>/a.py:1: TypeError\n==== 1 failed in 0.1s ====\n",
         "stderr": "AssertionError: 1\n"}
    assert _tail(r) == ["TypeError: bad thing", "1 failed in 0.1s"]
    assert _tail({"stdout": "run-last-failure: rerun previous 1 failure\n1 failed in 0.03s", "stderr": ""}) == \
        ["run-last-failure: rerun previous 1 failure"]


def test_ast_policy_follows_package_import_name():
    assert verifier.ast_check("import attrs\nattrs.define\n", imp="attrs") == []
    assert verifier.ast_check("import pytest\n", imp="attrs")  # other third-party packages stay blocked
    assert verifier.ast_check("from attrs import _make\n", imp="attrs")


def test_package_spec_shape():
    from changelie.config import PACKAGES, PackageSpec
    assert set(PACKAGES["pytest"]) == set(PackageSpec.__annotations__)
