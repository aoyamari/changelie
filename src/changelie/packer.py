"""Packer: fetch official PyPI sdists and pack them into Savant messages.

Msg 1 = manifest + full src/ + testing/ of version A.
Msg 2 = full src/ + testing/ of version B + ONLY the changelog section of version B
        + the deprecations page of version B (when the sdist ships one).
diff-only = unified diff of src/ + testing/ (A -> B) + changelog section + deprecations page of B.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import re
import subprocess
import tarfile
from pathlib import Path

import requests

PROJECT = Path(__file__).resolve().parents[2]
CACHE = PROJECT / ".cache-sdist"   # downloaded sdists (gitignored), always inside the checkout
PACKS = PROJECT / "packs"
from changelie.config import PACKAGES, find_leaks, leak_patterns


def fetch_sdist(pkg: str, version: str) -> Path:
    CACHE.mkdir(parents=True, exist_ok=True)
    meta = requests.get(f"https://pypi.org/pypi/{pkg}/{version}/json", timeout=30).json()
    sd = next(u for u in meta["urls"] if u["packagetype"] == "sdist")
    dest = CACHE / sd["filename"]
    if not dest.exists():
        dest.write_bytes(requests.get(sd["url"], timeout=120).content)
    digest = hashlib.sha256(dest.read_bytes()).hexdigest()
    if digest != sd["digests"]["sha256"]:
        raise SystemExit(f"sha256 mismatch for {dest}")
    out = CACHE / "x"
    tree = out / f"{pkg}-{version}"
    if not tree.exists():
        with tarfile.open(dest) as tf:
            tf.extractall(out, filter="data")
    return tree


def iter_files(tree: Path, cfg: dict):
    for sub in cfg["subdirs"]:
        for p in sorted((tree / sub).rglob("*")):
            if not p.is_file() or cfg["skip_parts"] & set(p.parts):
                continue
            try:
                text = p.read_text(encoding="utf-8")
            except UnicodeDecodeError:
                continue  # binary fixture, skip
            yield p.relative_to(tree).as_posix(), text


def changelog_section(tree: Path, version: str, cfg: dict) -> str:
    text = (tree / cfg["changelog"]).read_text(encoding="utf-8")
    heads = list(re.finditer(cfg["changelog_head"], text, re.M))
    for i, m in enumerate(heads):
        if m.group(1) == version:
            end = heads[i + 1].start() if i + 1 < len(heads) else len(text)
            return text[m.start():end].rstrip() + "\n"
    raise SystemExit(f"changelog section {version} not found")


def files_block(files) -> str:
    return "".join(f'<file path="{p}">\n{t}\n</file>\n' for p, t in files)


def deprecations_doc(tree: Path, cfg: dict) -> str:
    p = tree / cfg["deprecations"] if cfg.get("deprecations") else None
    return p.read_text(encoding="utf-8") if p and p.exists() else ""


def tag(pkg: str, va: str, vb: str) -> str:
    return f"{pkg}-{va}_{vb}"


def docs_for(pkg: str, vb: str) -> dict:
    """Changelog section + deprecations page of vB (used by the doc judge)."""
    cfg = PACKAGES[pkg]
    tb = fetch_sdist(pkg, vb)
    return {"changelog": changelog_section(tb, vb, cfg), "deprecations": deprecations_doc(tb, cfg)}


def build(pkg: str, va: str, vb: str) -> dict:
    if pkg not in PACKAGES:
        raise SystemExit(f"package {pkg!r} has no sdist layout in config.PACKAGES yet")
    cfg = PACKAGES[pkg]
    ta, tb = fetch_sdist(pkg, va), fetch_sdist(pkg, vb)
    fa, fb = list(iter_files(ta, cfg)), list(iter_files(tb, cfg))
    cl = changelog_section(tb, vb, cfg)
    dep = deprecations_doc(tb, cfg)
    depblock = (f"=== DEPRECATIONS PAGE OF {pkg} {vb} ({cfg['deprecations']}, full) ===\n{dep}\n" if dep else "")
    manifest = "\n".join(f"{p}\t{t.count(chr(10))} lines" for p, t in fa)
    msg1 = (f"=== VERSION A: {pkg} {va} (official PyPI sdist) ===\n"
            f"MANIFEST ({len(fa)} files):\n{manifest}\n\n" + files_block(fa) + f"=== END VERSION A ({pkg} {va}) ===")
    msg2 = (f"=== VERSION B: {pkg} {vb} (official PyPI sdist) ===\n"
            f"MANIFEST ({len(fb)} files):\n" + "\n".join(p for p, _ in fb) + "\n\n" + files_block(fb)
            + f"=== CHANGELOG OF {pkg} {vb} (this release section only) ===\n{cl}" + depblock
            + f"=== END VERSION B ({pkg} {vb}) ===")
    excl = sum((["-x", x] for x in cfg["skip_parts"]), [])
    diff = "".join(subprocess.run(["diff", "-ruN", *excl, f"{pkg}-{va}/{sub}", f"{pkg}-{vb}/{sub}"],
                                  cwd=CACHE / "x", capture_output=True, text=True).stdout for sub in cfg["subdirs"])
    diffmsg = (f"=== UNIFIED DIFF {pkg} {va} -> {vb} ({', '.join(cfg['subdirs'])}) ===\n{diff}\n"
               f"=== CHANGELOG OF {pkg} {vb} (this release section only) ===\n{cl}" + depblock + "=== END ===")
    PACKS.mkdir(exist_ok=True)
    t = tag(pkg, va, vb)
    out = {"msg1": msg1, "msg2": msg2, "diff": diffmsg}
    pats = leak_patterns(pkg, va, vb)
    stats = {"leak_patterns": pats, "has_deprecations": bool(dep)}
    for k, v in out.items():
        (PACKS / f"{t}.{k}.txt").write_text(v, encoding="utf-8")
        stats[k] = {"chars": len(v), "est_tokens": int(len(v) / 3.9), "leaks": find_leaks(v, pats)}
    stats["files_a"], stats["files_b"] = len(fa), len(fb)
    stats["diff_lines"] = diff.count("\n")
    (PACKS / f"{t}.stats.json").write_text(json.dumps(stats, indent=1))
    return stats


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--pkg", default="pytest")
    ap.add_argument("--va", default="9.0.3")
    ap.add_argument("--vb", default="9.1.0")
    a = ap.parse_args()
    print(json.dumps(build(a.pkg, a.va, a.vb), indent=1))


if __name__ == "__main__":
    main()
