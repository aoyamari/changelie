"""LEGACY (Phase 1 gate; see pipeline.Run.evaluate for Phase 2). Verify a run's probes in dual venvs + attribute divergences using fix-release venvs (eval only)."""
import json, sys
from pathlib import Path
from changelie.verifier import run_probe, UNSHARE
from gate_verify import classify
from changelie.savant import PROJECT

KW = {"#14591": ["indirect"], "#14608": ["addoption", "initial conftest", "tests/conftest", "test*"],
      "#14683": ["rootdir"], "#14533": ["autouse", "doctest-modules", "doctest_modules"]}

def main(name):
    d = PROJECT / "runs" / f"{name}_probes"
    probes = json.loads((d / "probes.json").read_text())
    out = []
    for i, p in enumerate(probes):
        r = classify(p["script"])
        rec = {"n": i + 1, "id": p["id"], "public_api": p["public_api"], "changelog_check": p["changelog_check"],
               "tested_in_vB": p["tested_in_vB"], "verdict": r["verdict"], "exception": r.get("exception"),
               "reason": r.get("reason"), "violations": r.get("violations")}
        if r["verdict"] == "divergence":
            rec["fixed_in_9.1.1"] = run_probe(p["script"], "9.1.1")["rc"] == 0
            rec["fixed_in_9.2.0"] = run_probe(p["script"], "9.2.0")["rc"] == 0
        text = (p["script"] + p["claim_vA"] + p["claim_vB"] + p["evidence"]).lower()
        rec["kw"] = [k for k, ws in KW.items() if any(w in text for w in ws)]
        rec["vB_tail"] = (r.get("vB") or r.get("vA") or {}).get("stdout", "")[-600:] + (r.get("vB") or r.get("vA") or {}).get("stderr", "")[-400:]
        out.append(rec)
        print(f"p{i+1:02d} {r['verdict']:<34} {str(rec.get('fixed_in_9.1.1','')):<5} {str(rec.get('fixed_in_9.2.0','')):<5} kw={rec['kw']} cl={p['changelog_check'][:40]!r} | {p['id'][:60]}", flush=True)
    (PROJECT / "runs" / f"{name}_verify.json").write_text(json.dumps({"unshare": UNSHARE, "results": out}, indent=1))

if __name__ == "__main__":
    main(sys.argv[1])
