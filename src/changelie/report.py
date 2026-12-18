"""Render a run's results.json as Markdown."""

from __future__ import annotations

import json
from pathlib import Path

from changelie.savant import PROJECT

TIER_ORDER = ["verified_undocumented_divergence", "changelog_gap_in_deprecations", "documented_in_changelog",
              "griffe_catchable", "api_break_not_in_griffe", "same_behavior", "invalid", "flaky", "rejected_ast"]


def load(name: str) -> dict:
    return json.loads((PROJECT / "runs" / name / "results.json").read_text())


def summary(r: dict) -> dict:
    reqs = [q for q in r.get("requests", []) if q["name"].startswith(("pass_", "repair_"))]
    gen = [q for q in reqs if q["name"].startswith("pass_")]
    inp = sum(q["input"] or 0 for q in reqs)
    cac = sum(q["cached"] or 0 for q in reqs)
    probes = r.get("probes", [])
    runnable = [p for p in probes if p["verify"]["verdict"] not in ("rejected_ast", "invalid")]
    final = r.get("final_probes", [])
    tiers = {t: [p["key"] for p in final if p.get("tier") == t] for t in TIER_ORDER}
    rep = r.get("repair", {})
    return {
        "probes": len(probes), "runnable": len(runnable),
        "runnable_rate": f"{len(runnable)}/{len(probes)}" if probes else "-",
        "input": inp, "cached": cac, "cache_rate": (cac / inp) if inp else 0,
        "output": sum(q["output"] or 0 for q in reqs), "reasoning": sum(q["reasoning"] or 0 for q in reqs),
        "pass_latency": [q["elapsed_s"] for q in gen], "cuts": sum(bool(q["cut"]) for q in r.get("requests", [])),
        "repair_attempted": len(rep.get("attempted", [])), "repair_rescued": len(rep.get("rescued", [])),
        "repair_requests": rep.get("requests", 0),
        "tiers": tiers, "eval": r.get("eval"),
    }


def _tail(r: dict | None, n=900) -> str:
    if not r:
        return "(not run)"
    return f"exit={r.get('rc')}\n" + ((r.get("stdout") or "")[-n:] + (r.get("stderr") or "")[-400:]).strip()


def render(name: str) -> str:
    r = load(name)
    s = summary(r)
    L = [f"# changelie report: {r['pkg']} {r['va']} → {r['vb']} (`{r['mode']}`, run `{name}`)", "",
         f"- reasoning_effort: `{r.get('effort')}`; max probes/pass: {r.get('max_per_pass')}; unshare -rn: {r.get('unshare')}",
         f"- griffe breaking changes: {r['griffe']['n_breaking']}" +
         "".join(f"\n  - {b['explain']}" for b in r["griffe"]["breaks"][:20]),
         f"- leak guard patterns: {len(r.get('leak_patterns', []))}", ""]
    if r["mode"] == "griffe":
        return "\n".join(L)
    if r.get("warnings"):
        L += ["## ⚠ Warnings", ""] + [f"- **{w['where']}**: {w['msg']}" for w in r["warnings"]] + [""]
    L += ["## Requests", "", "| request | input | cached | output | reasoning | first content s | total s | cut |",
          "|---|---:|---:|---:|---:|---:|---:|---|"]
    for q in r.get("requests", []):
        L.append(f"| {q['name']} | {q['input'] or '-':,} | {q['cached'] or 0:,} | {q['output'] or '-'} | {q['reasoning'] or '-'} | "
                 f"{q['first_content_s']} | {q['elapsed_s']} | {q['cut']} |" if q["input"] else
                 f"| {q['name']} | - | - | - | - | - | {q['elapsed_s']} | {q['cut']} |")
    L += ["", "## Summary", "",
          f"- probes after dedup: {s['probes']} (raw per pass {r.get('n_raw')}, dedup dropped {r.get('dedup_dropped')})",
          f"- runnable (AST ok + passes on vA): {s['runnable_rate']}",
          f"- self-repair: {s['repair_rescued']}/{s['repair_attempted']} rescued ({s['repair_requests']} request(s))",
          f"- generation+repair tokens: input {s['input']:,}, cached {s['cached']:,} ({s['cache_rate']:.2%}), output {s['output']:,}"]
    for t in TIER_ORDER:
        if s["tiers"][t]:
            L.append(f"- **{t}**: {', '.join(s['tiers'][t])}")
    if s["eval"]:
        L.append(f"- eval recall: {s['eval']['recall']}/{s['eval']['n_targets']} — {s['eval']['target_hits']}")
    L += ["", "## Probes", "", "| key | verdict / tier | 3× vA pass | 3× vB fail | public API | id |", "|---|---|---|---|---|---|"]
    for p in r.get("final_probes", []):
        v = p["verify"]
        L.append(f"| {p['key']} | {p.get('tier')} | {v.get('vA_pass', '-')} | {v.get('vB_fail', '-')} | "
                 f"`{p['public_api'][:60]}` | {p['id'][:70]} |")
    L += ["", "## Findings (evidence)", ""]
    for p in r.get("final_probes", []):
        if p.get("tier") not in TIER_ORDER[:5]:
            continue
        d = p.get("doc", {})
        L += [f"### {p['key']} — {p['id']}  [{p['tier']}]", "",
              f"- public API: `{p['public_api']}`", f"- {r['va']}: {p['claim_vA']}", f"- {r['vb']}: {p['claim_vB']}",
              f"- model changelog_check: {p['changelog_check']}",
              f"- doc judge: changelog quote verified={d.get('changelog_quote_verified')} «{d.get('changelog_quote', '')}»; "
              f"deprecations quote verified={d.get('deprecations_quote_verified')} «{d.get('deprecations_quote', '')}»",
              f"- attribution: {p.get('attribution')}" if p.get("attribution") else "",
              f"- later releases (exit code): {p.get('later')}" if p.get("later") else "",
              "", f"<details><summary>evidence + vA/vB output</summary>\n\n{p['evidence']}\n\n```\n[{r['va']}] {_tail(p['verify'].get('vA'))}\n```\n```\n[{r['vb']}] {_tail(p['verify'].get('vB'))}\n```\n</details>", ""]
    return "\n".join(x for x in L if x is not None)


def write(name: str, out: str | None = None) -> Path:
    p = Path(out) if out else PROJECT / "runs" / name / "report.md"
    p.write_text(render(name))
    return p
