"""Baseline (a): griffe.find_breaking_changes on the public `pytest` API, vA vs vB."""
import json, sys
from pathlib import Path
import griffe

PROJECT = Path(__file__).resolve().parents[2]

def load(v, pkg="pytest"):
    sp = next((PROJECT / ".venvs" / f"venv-{v}" / "lib").glob("python3.*/site-packages"))
    return griffe.load(pkg, search_paths=[str(sp)], resolve_aliases=True, resolve_external=False,
                       allow_inspection=False, store_source=False), sp

def breaking(pkg: str, va: str, vb: str) -> list[dict]:
    """griffe.find_breaking_changes on the public API, saved to eval/baselines/griffe_<pkg>-<va>_<vb>.json."""
    old, _ = load(va, pkg); new, _ = load(vb, pkg)
    out = []
    for b in griffe.find_breaking_changes(old, new):
        try: expl = b.explain(style=griffe.ExplanationStyle.ONE_LINE)
        except Exception: expl = str(b)
        out.append({"kind": b.kind.value, "obj": b.obj.path, "explain": expl})
    d = PROJECT / "eval" / "baselines"; d.mkdir(parents=True, exist_ok=True)
    (d / f"griffe_{pkg}-{va}_{vb}.json").write_text(json.dumps({"va": va, "vb": vb, "breaks": out}, indent=1))
    return out


def symbols(breaks: list[dict]) -> list[str]:
    """Names usable for matching probe failures (last path component of each broken object)."""
    return sorted({b["obj"].split(".")[-1] for b in breaks if len(b["obj"].split(".")[-1]) > 3})


def main(va="9.0.3", vb="9.1.0"):
    old, _ = load(va); new, _ = load(vb)
    breaks = []
    for b in griffe.find_breaking_changes(old, new):
        try: expl = b.explain(style=griffe.ExplanationStyle.ONE_LINE)
        except Exception: expl = str(b)
        breaks.append({"kind": b.kind.value, "obj": b.obj.path, "explain": expl})
    keys = {"#14591": ["parametriz", "indirect", "fixture"], "#14608": ["conftest", "initial", "addoption"],
            "#14683": ["rootdir", "conftest", "doctest_namespace"]}
    touch = {k: [x["explain"] for x in breaks if any(w in x["explain"].lower() for w in ws)] for k, ws in keys.items()}
    res = {"va": va, "vb": vb, "n_breaking": len(breaks), "breaks": breaks, "keyword_touch": touch}
    out = PROJECT / "eval" / "baselines" / "griffe.json"
    out.write_text(json.dumps(res, indent=1))
    print(json.dumps({"n_breaking": len(breaks), "touch_counts": {k: len(v) for k, v in touch.items()}}, indent=1))
    for x in breaks: print(" -", x["explain"])

if __name__ == "__main__":
    main(*sys.argv[1:])
