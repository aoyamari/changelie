"""Side-by-side Markdown table for several runs (eval only): python -m changelie.eval_table RUN [RUN ...]"""

from __future__ import annotations

import sys

from changelie.report import load, summary


def table(names: list[str]) -> str:
    rs = [(n, load(n)) for n in names]
    ss = [summary(r) for _, r in rs]
    def row(label, f):
        return f"| {label} | " + " | ".join(str(f(r, s)) for (_, r), s in zip(rs, ss)) + " |"
    def tgt(t):
        def f(r, s):
            e = s["eval"]
            if not e:
                return "-"
            h = e["target_hits"].get(t, [])
            return f"✅ {','.join(h)}" if h else "✗"
        return f
    targets = sorted({t for _, r in rs for t in ((r.get("eval") or {}).get("target_hits") or {})})
    lines = ["| | " + " | ".join(f"`{n}`" for n, _ in rs) + " |", "|---|" + "---|" * len(rs),
             row("pair / mode", lambda r, s: f"{r['va']}→{r['vb']} {r['mode']}"),
             row("input tok (pass+repair)", lambda r, s: f"{s['input']:,}"),
             row("cached tok", lambda r, s: f"{s['cached']:,} ({s["cache_rate"]:.2%})"),
             row("output tok (reasoning)", lambda r, s: f"{s['output']:,} ({s['reasoning']:,})"),
             row("latency per pass (s)", lambda r, s: " / ".join(f"{x:.0f}" for x in s["pass_latency"] if x)),
             row("server cuts (1800 s)", lambda r, s: s["cuts"]),
             row("probes (after dedup)", lambda r, s: s["probes"]),
             row("runnable", lambda r, s: s["runnable_rate"]),
             row("self-repair rescued", lambda r, s: f"{s['repair_rescued']}/{s['repair_attempted']}"),
             row("divergent 3×/3× (all kinds)", lambda r, s: sum(len(s["tiers"][t]) for t in list(s["tiers"])[:5])),
             row("verified_undocumented", lambda r, s: len(s["tiers"]["verified_undocumented_divergence"])),
             row("changelog_gap (deprecations)", lambda r, s: len(s["tiers"]["changelog_gap_in_deprecations"])),
             row("documented_in_changelog", lambda r, s: len(s["tiers"]["documented_in_changelog"])),
             row("griffe_catchable / api_break", lambda r, s: f"{len(s['tiers']['griffe_catchable'])} / {len(s['tiers']['api_break_not_in_griffe'])}"),
             row("same / invalid / flaky / ast", lambda r, s: " / ".join(str(len(s["tiers"][t])) for t in ("same_behavior", "invalid", "flaky", "rejected_ast")))]
    for t in targets:
        lines.append(row(f"recall {t}", tgt(t)))
    if targets:
        lines.append(row("recall total", lambda r, s: f"{s['eval']['recall']}/{s['eval']['n_targets']}" if s["eval"] else "-"))
    return "\n".join(lines)


if __name__ == "__main__":
    print(table(sys.argv[1:]))
