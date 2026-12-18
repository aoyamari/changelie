"""Dual-venv verifier.

A probe is a standalone Python script: exit 0 = behaviour matches version A,
non-zero = differs. Each probe runs in its own tmpdir (cwd + HOME, removed afterwards),
with a scrubbed environment (no API key), a 60 s timeout that kills the whole process group,
no network (``unshare -rn``) and, when the kernel allows a mount namespace, the invoking
user's credential directories (~/.config, ~/.ssh, ...) hidden behind empty tmpfs mounts.

This is isolation for model-written test scripts, not a sandbox against hostile code:
the rest of the filesystem stays readable and writable as the invoking user.
"""

from __future__ import annotations

import ast
import os
import shutil
import signal
import subprocess
import sys
import tempfile
import time
from pathlib import Path

PROJECT = Path(__file__).resolve().parents[2]
VENVS = PROJECT / ".venvs"
TIMEOUT = 60
ALLOWED_TOP = set(sys.stdlib_module_names) | {"pytest"}
GRIFFE_CATCHABLE = ("ImportError", "ModuleNotFoundError", "AttributeError")


def _unshare_ok() -> bool:
    if not shutil.which("unshare"):
        return False
    try:
        return subprocess.run(["unshare", "-rn", "true"], capture_output=True, timeout=10).returncode == 0
    except Exception:
        return False


UNSHARE = _unshare_ok()

# Credential dirs hidden from probes (inside the probe's own mount namespace only).
MASK_DIRS = [str(Path.home() / d) for d in (".config", ".ssh", ".aws", ".gnupg", ".docker", ".claude", ".kube")
             if (Path.home() / d).is_dir()]
# Mount each path given before "--" as an empty tmpfs, then exec the command after it.
# Paths are passed as positional arguments, never interpolated into the shell text.
_MASK_SH = 'while [ "$1" != "--" ]; do mount -t tmpfs none "$1" || exit 97; shift; done; shift; exec "$@"'


def _mask_ok() -> bool:
    if not UNSHARE or not MASK_DIRS:
        return False
    try:
        r = subprocess.run(["unshare", "-rnm", "sh", "-c", _MASK_SH, "sh", *MASK_DIRS, "--", "true"],
                           capture_output=True, timeout=10)
        return r.returncode == 0
    except Exception:
        return False


MASK = _mask_ok()


def sandbox_cmd(cmd: list[str]) -> list[str]:
    if MASK:
        return ["unshare", "-rnm", "sh", "-c", _MASK_SH, "sh", *MASK_DIRS, "--", *cmd]
    if UNSHARE:
        return ["unshare", "-rn", *cmd]
    return cmd


def ast_check(src: str) -> list[str]:
    """Return a list of policy violations (empty = OK)."""
    try:
        tree = ast.parse(src)
    except SyntaxError as e:
        return [f"syntax error: {e}"]
    bad = []
    for n in ast.walk(tree):
        if isinstance(n, ast.Import):
            for a in n.names:
                top = a.name.split(".")[0]
                if top not in ALLOWED_TOP or top == "_pytest" or (top == "pytest" and "." in a.name):
                    bad.append(f"import {a.name}")
        elif isinstance(n, ast.ImportFrom):
            mod = n.module or ""
            top = mod.split(".")[0]
            if n.level or top not in ALLOWED_TOP or (top == "pytest" and mod != "pytest"):
                bad.append(f"from {mod} import ...")
            elif top == "pytest":
                bad += [f"from pytest import {a.name}" for a in n.names if a.name.startswith("_")]
        elif isinstance(n, ast.Attribute) and isinstance(n.value, ast.Name) and n.value.id == "pytest":
            if n.attr.startswith("_") and not n.attr.startswith("__"):
                bad.append(f"pytest.{n.attr}")
        elif isinstance(n, ast.Constant) and isinstance(n.value, str) and "_pytest" in n.value and "import" in n.value:
            bad.append("string mentions importing _pytest")
    return bad


def run_probe(src: str, version: str) -> dict:
    py = VENVS / f"venv-{version}" / "bin" / "python"
    if not py.exists():
        raise FileNotFoundError(f"no venv for version {version!r}: {py}")
    with tempfile.TemporaryDirectory(prefix="probe-", ignore_cleanup_errors=True) as td:
        work = Path(td) / "work"
        work.mkdir()
        (Path(td) / "probe.py").write_text(src, encoding="utf-8")
        env = {"PATH": "/usr/bin:/bin", "HOME": td, "PYTHONDONTWRITEBYTECODE": "1",
               "PYTHONHASHSEED": "0", "LANG": "C.UTF-8"}
        cmd = sandbox_cmd([str(py), str(Path(td) / "probe.py")])
        t0 = time.time()
        p = subprocess.Popen(cmd, cwd=work, env=env, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                             stdin=subprocess.DEVNULL, text=True, errors="replace", start_new_session=True)
        try:
            out, err = p.communicate(timeout=TIMEOUT)
            rc = p.returncode
        except subprocess.TimeoutExpired:
            try:
                os.killpg(p.pid, signal.SIGKILL)  # the probe and anything it spawned
            except ProcessLookupError:
                pass
            out, _ = p.communicate()
            rc, err = "timeout", "TIMEOUT"
    return {"rc": rc, "secs": round(time.time() - t0, 2), "stdout": (out or "")[-3000:], "stderr": (err or "")[-3000:]}


def last_exception(stderr: str) -> str | None:
    for line in reversed(stderr.strip().splitlines()):
        head = line.split(":")[0].strip()
        if head.endswith(("Error", "Exception", "Exit", "Interrupt")) and " " not in head:
            return head.split(".")[-1]
    return None


def _fail_kind(r: dict) -> str | None:
    """Exception class that made a probe exit non-zero (None = plain assert/exit)."""
    return last_exception(r["stderr"])


def verify(src: str, va: str, vb: str, griffe_syms: list[str] | tuple = (), n: int = 3,
           allowed_top: str = "pytest") -> dict:
    """Hardened check: n runs per version. A divergence must pass n/n under vA and fail n/n under vB.

    verdicts: rejected_ast | invalid | same_behavior | flaky | divergence | griffe_catchable |
              api_break_not_in_griffe
    """
    viol = ast_check(src)
    if viol:
        return {"verdict": "rejected_ast", "violations": viol, "reason": "; ".join(viol)}
    ra = [run_probe(src, va) for _ in range(n)]
    rb = [run_probe(src, vb) for _ in range(n)]
    pa = sum(r["rc"] == 0 for r in ra)
    fb = sum(r["rc"] not in (0, "timeout") for r in rb)
    tb = sum(r["rc"] == "timeout" for r in rb)
    res = {"vA": ra[0], "vB": rb[0], "vA_pass": f"{pa}/{n}", "vB_fail": f"{fb}/{n}",
           "vA_rcs": [r["rc"] for r in ra], "vB_rcs": [r["rc"] for r in rb]}
    if pa == 0:
        res.update(verdict="invalid", reason="does not pass on vA")
        return res
    if pa < n:
        res.update(verdict="flaky", reason=f"vA passes only {pa}/{n}")
        return res
    if fb == 0 and tb == 0:
        res.update(verdict="same_behavior", reason=f"passes on vB {n}/{n}")
        return res
    if tb:
        res.update(verdict="invalid" if tb == n else "flaky", reason=f"timeout on vB {tb}/{n}")
        return res
    if fb < n:
        res.update(verdict="flaky", reason=f"vB fails only {fb}/{n}")
        return res
    excs = {_fail_kind(r) for r in rb}
    exc = _fail_kind(rb[0])
    res["exception"] = exc
    if len(excs) > 1:
        res.update(verdict="flaky", reason=f"vB fails differently across runs: {sorted(map(str, excs))}")
        return res
    blob = "\n".join(r["stdout"] + r["stderr"] for r in rb)
    hit = [g for g in griffe_syms if g in src and g in blob]
    if hit:
        res.update(verdict="griffe_catchable", griffe_symbols=hit,
                   reason=f"vB failure involves symbol(s) griffe reports as broken: {hit}")
    elif exc in (None, "AssertionError", "SystemExit"):
        res["verdict"] = "divergence"
    elif exc in GRIFFE_CATCHABLE:
        res.update(verdict="api_break_not_in_griffe", reason=f"{exc} on vB, symbol not in griffe report")
    else:
        res.update(verdict="invalid", reason=f"setup/other error on vB: {exc}")
    return res
