"""Baseline (a): griffe.find_breaking_changes on the public `pytest` API, vA vs vB."""
import json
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
