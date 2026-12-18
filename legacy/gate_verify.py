"""LEGACY (Phase 1 gate) single-run verifier, kept only to reproduce the gate runs.

Phase 2+ uses changelie.verifier.verify (3x per version) via `changelie run`.
Usage: uv run python legacy/gate_verify.py probe.py [...] [--out f.json]  (CL_VA / CL_VB pick the venvs)
"""
import argparse
import json
import os
from pathlib import Path

from changelie.verifier import GRIFFE_CATCHABLE, UNSHARE, ast_check, last_exception, run_probe


def classify(src: str) -> dict:
    viol = ast_check(src)
    if viol:
        return {"verdict": "rejected_ast", "violations": viol}
    ra = run_probe(src, "9.0.3" if not os.environ.get("CL_VA") else os.environ["CL_VA"])
    if ra["rc"] != 0:
        return {"verdict": "invalid", "reason": "does not pass on vA", "vA": ra}
    rb = run_probe(src, os.environ.get("CL_VB", "9.1.0"))
    res = {"vA": ra, "vB": rb}
    if rb["rc"] == 0:
        res["verdict"] = "same_behavior"
    elif rb["rc"] == "timeout":
        res["verdict"] = "invalid"; res["reason"] = "timeout on vB"
    else:
        exc = last_exception(rb["stderr"])
        res["exception"] = exc
        if exc in (None, "AssertionError", "SystemExit"):
            res["verdict"] = "divergence"
        elif exc in GRIFFE_CATCHABLE:
            res["verdict"] = "signature_break_griffe_catchable"
        else:
            res["verdict"] = "invalid"; res["reason"] = f"setup/other error on vB: {exc}"
    if res["verdict"] == "divergence":  # stability re-run
        ra2, rb2 = run_probe(src, os.environ.get("CL_VA", "9.0.3")), run_probe(src, os.environ.get("CL_VB", "9.1.0"))
        res["stable"] = ra2["rc"] == 0 and rb2["rc"] not in (0, "timeout")
        if not res["stable"]:
            res["verdict"] = "flaky"
    return res


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("probes", nargs="+", help="probe .py files")
    ap.add_argument("--out")
    a = ap.parse_args()
    results = {}
    for p in a.probes:
        r = classify(Path(p).read_text(encoding="utf-8"))
        results[p] = r
        print(f"{p}: {r['verdict']} {r.get('exception') or r.get('reason') or ''}", flush=True)
    print(f"unshare -rn: {'ON' if UNSHARE else 'OFF (fallback)'}")
    if a.out:
        Path(a.out).write_text(json.dumps({"unshare": UNSHARE, "results": results}, indent=1))



if __name__ == "__main__":
    main()
