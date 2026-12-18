"""changelie CLI.

    changelie run <package> <vA> <vB> [--mode full|diff-only|griffe] [--out report.md] [--name RUN]
    changelie report <RUN> [--out report.md]
    changelie replay <RUN> <KEY>      re-run one saved probe 3x per version (no API call)

Needs SUBQ_API_KEY in the environment for full / diff-only (`export SUBQ_API_KEY=...`).
reasoning_effort defaults to low (override with CL_EFFORT=default|medium|high).
"""

from __future__ import annotations

import argparse
import re
import time

from changelie import report
from changelie.pipeline import Run


SAFE = re.compile(r"[A-Za-z0-9][A-Za-z0-9._+-]{0,79}")  # versions, package and run names: no paths


def _safe(kind: str):
    def check(v: str) -> str:
        if not SAFE.fullmatch(v):
            raise argparse.ArgumentTypeError(f"invalid {kind} {v!r} (allowed: letters, digits, . _ + -)")
        return v
    return check


def main() -> None:
    ap = argparse.ArgumentParser(prog="changelie", description="Find undocumented behavior changes between two releases.")
    sub = ap.add_subparsers(dest="cmd", required=True)
    r = sub.add_parser("run", help="run the pipeline on one release pair")
    r.add_argument("package", type=_safe("package")); r.add_argument("va", type=_safe("version"))
    r.add_argument("vb", type=_safe("version"))
    r.add_argument("--mode", choices=["full", "diff-only", "griffe"], default="full")
    r.add_argument("--out", help="write the Markdown report here (default runs/<name>/report.md)")
    r.add_argument("--name", type=_safe("run name"), help="run name (default <pkg>-<vA>_<vB>-<mode>-<timestamp>)")
    r.add_argument("--max-per-pass", type=int, default=6)
    r.add_argument("--no-repair", action="store_true")
    g = sub.add_parser("report", help="re-render a run's report")
    g.add_argument("name", type=_safe("run name")); g.add_argument("--out")
    p = sub.add_parser("replay", help="re-run one saved probe 3x under each version (offline)")
    p.add_argument("name", type=_safe("run name")); p.add_argument("key", type=_safe("probe key"))
    a = ap.parse_args()
    if a.cmd == "run":
        from changelie.config import PACKAGES
        if a.package not in PACKAGES:
            ap.error(f"package {a.package!r} not supported yet (supported: {', '.join(PACKAGES)})")
        name = a.name or f"{a.package}-{a.va}_{a.vb}-{a.mode}-{time.strftime('%m%d%H%M')}"
        Run(a.package, a.va, a.vb, a.mode, name, maxp=a.max_per_pass, repair=not a.no_repair).run()
        print("report:", report.write(name, a.out))
    elif a.cmd == "replay":
        replay(a.name, a.key)
    else:
        print("report:", report.write(a.name, a.out))


def _tail(r: dict) -> list[str]:
    """The most telling exception line (with a message) plus the most telling pytest summary line."""
    lines = [ln.strip() for ln in (r.get("stdout", "") + "\n" + r.get("stderr", "")).splitlines()]
    lines = [ln for ln in lines if ln and not ln.startswith(("/", "<", ">"))]
    errs = ([ln for ln in lines if re.match(r"E\s+\w+(Error|Exception): ", ln)]
            or [ln for ln in lines if "Error: " in ln and not re.fullmatch(r"AssertionError: \d*", ln)])
    lf = [ln for ln in lines if ln.startswith("run-last-failure")]
    summ = lf or [ln.strip("= ") for ln in lines if re.search(r"\d+ (passed|failed|deselected)", ln)]
    out = ([re.sub(r"^E\s+", "", errs[0])] if errs else []) + (summ[-1:] if summ else [])
    return [ln[:110] for ln in out]


def replay(name: str, key: str) -> None:
    import json
    from changelie.savant import PROJECT
    from changelie.verifier import verify
    res = json.loads((PROJECT / "runs" / name / "results.json").read_text())
    probes = {p["key"]: p for p in res.get("final_probes", []) + res.get("repaired", [])}
    if key not in probes:
        raise SystemExit(f"no probe {key!r} in {name} (have: {', '.join(sorted(probes))})")
    pr = probes[key]
    print(f"probe {key}: {pr['id']}\n  api: {pr['public_api']}")
    from changelie.config import PACKAGES
    v = verify(pr["script"], res["va"], res["vb"], (res.get("griffe") or {}).get("symbols", []),
               imp=PACKAGES[res["pkg"]]["import_name"])
    for side, ver, rcs in (("vA", res["va"], v["vA_rcs"]), ("vB", res["vb"], v["vB_rcs"])):
        print(f"  [{ver}] exit codes {rcs}")
        for ln in _tail(v[side]):
            print(f"      {ln}")
    print(f"  verdict now: {v['verdict']} (vA pass {v['vA_pass']}, vB fail {v['vB_fail']})")
    if pr.get("tier"):
        print(f"  saved tier : {pr['tier']}")


if __name__ == "__main__":
    main()
