"""LEGACY (Phase 1 gate) single-pass runner, kept to reproduce the gate runs. Use `changelie run` instead.

Note: packs now also carry the deprecations page, so Msg2 differs from the gate runs."""
import json, os, sys, re
from pathlib import Path
from changelie.savant import chat, PROJECT

def messages(mode, tag="pytest-9.0.3_9.1.0"):
    P = PROJECT / "prompts"; K = PROJECT / "packs"
    sysm = {"role": "system", "content": (P / "system.txt").read_text()}
    itxt = (P / "instructions.txt").read_text().format(pkg="pytest", imp="pytest", maxp=os.environ.get("CL_MAXPROBES", "12"))
    instr = {"role": "user", "content": itxt +
             "\nOutput JSON only, matching: {\"probes\": [{\"id\", \"public_api\", \"claim_vA\", \"claim_vB\", \"evidence\", \"changelog_check\", \"tested_in_vB\", \"script\"}]}"}
    if mode == "full":
        return [sysm, {"role": "user", "content": (K / f"{tag}.msg1.txt").read_text()},
                {"role": "user", "content": (K / f"{tag}.msg2.txt").read_text()}, instr]
    if mode == "diff":
        return [sysm, {"role": "user", "content": (K / f"{tag}.diff.txt").read_text()}, instr]
    raise SystemExit(mode)

def leak_guard(msgs):
    txt = "\n".join(m["content"] for m in msgs)
    bad = [p for p in (r"\b14591\b", r"\b14608\b", r"\b14683\b", r"\b14942\b", r"\b9\.1\.1\b", r"\b9\.2\.0\b") if re.search(p, txt)]
    if bad: raise SystemExit(f"LEAK GUARD: {bad}")

def main(mode, name):
    msgs = messages(mode); leak_guard(msgs)
    rf = json.loads((PROJECT / "prompts" / "schema.json").read_text())
    m = chat(msgs, name, response_format=rf)
    print(json.dumps({k: m.get(k) for k in ("status", "headers_s", "first_data_s", "first_content_s", "elapsed_s", "usage", "finish")}, indent=1))
    t = m["content"].strip()
    if t.startswith("```"): t = t.strip("`").split("\n", 1)[1]
    probes = json.loads(t)["probes"]
    d = PROJECT / "runs" / f"{name}_probes"; d.mkdir(exist_ok=True)
    for i, p in enumerate(probes):
        (d / f"p{i+1:02d}.py").write_text(p["script"])
    (d / "probes.json").write_text(json.dumps(probes, indent=1))
    print(len(probes), "probes ->", d)

if __name__ == "__main__":
    main(*sys.argv[1:])
