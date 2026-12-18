"""End-to-end changelie pipeline for one (package, vA, vB) pair.

full      : [system, Msg1 = vA source, Msg2 = vB source + changelog + deprecations page] + focused Msg3 per pass.
            Msg1/Msg2 are byte-identical across every request of the pair, so they hit the prompt cache.
diff-only : [system, unified diff + changelog + deprecations page] + the same focused Msg3 per pass.
griffe    : griffe.find_breaking_changes only.

Then: dedup -> verify 3x per version -> self-repair once (same cached prefix) -> verify 3x ->
griffe cross-check -> doc judge (verbatim quotes, checked by substring) -> 3-tier classification.
"""

from __future__ import annotations

import hashlib
import json
import re
import subprocess
import threading
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from changelie import griffe_baseline, packer
from changelie.config import GROUND_TRUTH, PACKAGES, find_leaks, leak_patterns
from changelie.savant import PROJECT, chat, effort
from changelie.verifier import UNSHARE, run_probe, verify

PROMPTS = PROJECT / "prompts"
PASSES = ("A", "B")
DIVERGENT = ("divergence", "griffe_catchable", "api_break_not_in_griffe")
REPAIRABLE = ("invalid", "same_behavior", "rejected_ast")


# ---------------------------------------------------------------- setup
def ensure_venv(pkg: str, v: str) -> Path:
    d = PROJECT / ".venvs" / f"venv-{v}"
    if not (d / "bin" / "python").exists():
        subprocess.run(["uv", "venv", "-q", "--python", "3.12", str(d)], check=True)
        subprocess.run(["uv", "pip", "install", "-q", "--python", str(d / "bin" / "python"), f"{pkg}=={v}"], check=True)
    return d


def ensure_packs(pkg: str, va: str, vb: str) -> str:
    t = packer.tag(pkg, va, vb)
    if not (packer.PACKS / f"{t}.stats.json").exists():
        packer.build(pkg, va, vb)
    st = json.loads((packer.PACKS / f"{t}.stats.json").read_text())
    if "has_deprecations" not in st:  # pack from the gate (no deprecations page) -> rebuild
        packer.build(pkg, va, vb)
    return t


def schema(maxp: int) -> dict:
    s = json.loads((PROMPTS / "schema.json").read_text())
    s["json_schema"]["schema"]["properties"]["probes"]["maxItems"] = maxp
    return s


def prefix(mode: str, t: str) -> list[dict]:
    sysm = {"role": "system", "content": (PROMPTS / "system.txt").read_text()}
    K = packer.PACKS
    if mode == "full":
        return [sysm, {"role": "user", "content": (K / f"{t}.msg1.txt").read_text()},
                {"role": "user", "content": (K / f"{t}.msg2.txt").read_text()}]
    if mode == "diff-only":
        return [sysm, {"role": "user", "content": (K / f"{t}.diff.txt").read_text()}]
    raise SystemExit(f"unknown mode {mode}")


OUT_LINE = ("\nOutput JSON only, matching: {\"probes\": [{\"id\", \"public_api\", \"claim_vA\", \"claim_vB\", "
            "\"evidence\", \"changelog_check\", \"tested_in_vB\", \"script\"}]}")


def pass_instruction(pkg: str, pss: str, maxp: int) -> str:
    cfg = PACKAGES[pkg]
    inst = PROMPTS / f"instructions.{pkg}.txt"  # per-package rules; instructions.txt is the pytest one
    if not inst.exists():
        inst = PROMPTS / "instructions.txt"
    base = inst.read_text().format(pkg=pkg, maxp=maxp, imp=cfg["import_name"])
    focus = PROMPTS / f"pass_{pss}.{pkg}.txt"  # per-package focus text; pass_X.txt is the pytest one
    if not focus.exists():
        focus = PROMPTS / f"pass_{pss}.txt"
    return base + "\n" + focus.read_text() + OUT_LINE


def leak_guard(msgs: list[dict], pats: list[str]) -> None:
    bad = find_leaks("\n".join(m["content"] for m in msgs), pats)
    if bad:
        raise SystemExit(f"LEAK GUARD: {bad}")


def parse_probes(text: str) -> list[dict]:
    t = text.strip()
    if t.startswith("```"):
        t = t.strip("`").split("\n", 1)[1]
    return json.loads(t)["probes"]


def usage_row(m: dict) -> dict:
    u = m.get("usage") or {}
    return {"name": m["run"], "status": m.get("status"), "attempt": m.get("attempt"),
            "effort": m.get("reasoning_effort"),
            "input": u.get("prompt_tokens"), "cached": (u.get("prompt_tokens_details") or {}).get("cached_tokens"),
            "output": u.get("completion_tokens"),
            "reasoning": (u.get("completion_tokens_details") or {}).get("reasoning_tokens"),
            "headers_s": m.get("headers_s"), "first_data_s": m.get("first_data_s"),
            "first_content_s": m.get("first_content_s"), "elapsed_s": m.get("elapsed_s"),
            "cut": m.get("cut"), "finish": m.get("finish"), "stream_error": m.get("stream_error")}


def norm_ws(s: str) -> str:
    return re.sub(r"\s+", " ", s.replace("``", "`")).strip().lower()


def quote_ok(q: str, doc: str) -> bool:
    if not q or len(q.split()) < 3:
        return False
    d = norm_ws(doc)
    parts = [norm_ws(p) for p in re.split(r"\.\.\.|…", q) if len(p.strip()) > 8]
    return bool(parts) and all(p in d for p in parts)


# ---------------------------------------------------------------- the run
class Run:
    def __init__(self, pkg: str, va: str, vb: str, mode: str, name: str, maxp: int = 6, repair: bool = True,
                 log=print):
        self.pkg, self.va, self.vb, self.mode, self.name, self.maxp, self.do_repair = pkg, va, vb, mode, name, maxp, repair
        self.dir = PROJECT / "runs" / name
        self.dir.mkdir(parents=True, exist_ok=True)
        self.requests: list[dict] = []
        self.lock = threading.Lock()
        self._log = log
        self.res: dict = {"name": name, "pkg": pkg, "va": va, "vb": vb, "mode": mode, "max_per_pass": maxp,
                          "effort": effort(), "unshare": UNSHARE, "started": time.strftime("%Y-%m-%d %H:%M:%S UTC", time.gmtime())}

    def warn(self, where: str, msg: str):
        """Non-fatal problem that must not look like "no findings": kept in results.json and the report."""
        self.log(f"WARNING {where}: {msg}")
        with self.lock:
            self.res.setdefault("warnings", []).append({"where": where, "msg": msg})

    def log(self, *a):
        self._log(f"[{self.name} {time.strftime('%H:%M:%S')}]", *a, flush=True)

    def save(self):
        self.res["requests"] = self.requests
        (self.dir / "results.json").write_text(json.dumps(self.res, indent=1))

    def call(self, msgs, rname, rf, allow_retry_cut=True):
        leak_guard(msgs, self.pats)
        for k in range(2 if allow_retry_cut else 1):
            nm = rname if k == 0 else f"{rname}_retry"
            mf, cf = self.dir / f"{nm}.meta.json", self.dir / f"{nm}.content.txt"
            if mf.exists() and cf.exists():  # resume after a crash: reuse a finished response
                m = json.loads(mf.read_text()); m["content"] = cf.read_text()
                if not m.get("cut") and m.get("usage"):
                    self.log(f"reuse {nm}")
                    with self.lock:
                        self.requests.append(usage_row(m) | {"reused": True})
                    return m
            self.log(f"request {nm} ({sum(len(m['content']) for m in msgs):,} chars)")
            m = chat(msgs, nm, response_format=rf, runs_dir=self.dir)
            with self.lock:
                self.requests.append(usage_row(m))
            self.log(f"done {nm}: {usage_row(m)}")
            if not m.get("cut"):
                return m
        return m

    # -------------------------------------------------------- stages
    def setup(self):
        for v in (self.va, self.vb):
            ensure_venv(self.pkg, v)
        self.tag = ensure_packs(self.pkg, self.va, self.vb)
        self.pats = leak_patterns(self.pkg, self.va, self.vb)
        self.res["leak_patterns"] = self.pats
        self.breaks = griffe_baseline.breaking(self.pkg, self.va, self.vb)
        self.gsyms = griffe_baseline.symbols(self.breaks)
        self.res["griffe"] = {"n_breaking": len(self.breaks), "breaks": self.breaks, "symbols": self.gsyms}
        self.prefix = prefix(self.mode, self.tag) if self.mode != "griffe" else []

    def generate(self):
        if self.mode == "full":  # write the cache once, then the focused passes reuse it
            self.call(self.prefix + [{"role": "user", "content": "Reply with the single word OK."}], "warm", None, False)
        out: dict[str, list] = {}

        def one(pss, delay):
            time.sleep(delay)
            msgs = self.prefix + [{"role": "user", "content": pass_instruction(self.pkg, pss, self.maxp)}]
            m = self.call(msgs, f"pass_{pss}", schema(self.maxp))
            ps = []
            if m.get("cut"):
                self.warn(f"pass_{pss}", "stream cut by the server (after retry): 0 probes from this pass")
            else:
                try:
                    ps = parse_probes(m["content"])
                except (ValueError, KeyError, TypeError) as e:
                    self.warn(f"pass_{pss}", f"response is not valid probe JSON ({type(e).__name__}: {e}): 0 probes")
            for i, p in enumerate(ps):
                p["key"] = f"{pss}{i + 1:02d}"
                p["pass"] = pss
            out[pss] = ps

        with ThreadPoolExecutor(2) as ex:
            list(ex.map(lambda a: one(*a), [("A", 0), ("B", 30)]))
        raw = out.get("A", []) + out.get("B", [])
        seen_id, seen_sha, probes, dups = set(), set(), [], []
        for p in raw:
            nid = re.sub(r"[^a-z0-9]+", "-", p["id"].lower()).strip("-")
            sha = hashlib.sha256(p["script"].encode()).hexdigest()
            if nid in seen_id or sha in seen_sha:
                dups.append(p["key"])
                continue
            seen_id.add(nid); seen_sha.add(sha)
            probes.append(p)
        self.res["n_raw"] = {k: len(v) for k, v in out.items()}
        self.res["dedup_dropped"] = dups
        self.probes = probes
        pd = self.dir / "probes"; pd.mkdir(exist_ok=True)
        for p in probes:
            (pd / f"{p['key']}.py").write_text(p["script"])
        self.save()

    def verify_list(self, probes):
        def one(p):
            r = verify(p["script"], self.va, self.vb, self.gsyms, imp=PACKAGES[self.pkg]["import_name"])
            p["verify"] = {k: v for k, v in r.items()}
            return p
        with ThreadPoolExecutor(6) as ex:
            list(ex.map(one, probes))
        for p in probes:
            self.log(f"{p['key']:<5} {p['verify']['verdict']:<26} {p['verify'].get('reason') or ''} | {p['id'][:60]}")

    def repair(self):
        bad = [p for p in self.probes if p["verify"]["verdict"] in REPAIRABLE]
        self.res["repair"] = {"attempted": [p["key"] for p in bad], "requests": 0}
        if not bad or not self.do_repair:
            return
        cfg = PACKAGES[self.pkg]
        chunks = [bad[i:i + 3] for i in range(0, len(bad), 3)]
        repaired: list[dict] = []

        def item(p):
            v = p["verify"]
            def tail(r):
                return (f"exit={r.get('rc')}\nSTDOUT(tail):\n{(r.get('stdout') or '')[-1500:]}\n"
                        f"STDERR(tail):\n{(r.get('stderr') or '')[-1200:]}") if r else "(not run)"
            return (f"--- probe id: {p['id']}\nverdict: {v['verdict']} ({v.get('reason') or ''})\n"
                    f"public_api: {p['public_api']}\nclaim_vA: {p['claim_vA']}\nclaim_vB: {p['claim_vB']}\n"
                    f"script:\n{p['script']}\n[run under version A] {tail(v.get('vA'))}\n"
                    f"[run under version B] {tail(v.get('vB'))}\n")

        def one(ci_chunk):
            ci, chunk = ci_chunk
            time.sleep(ci * 25)
            txt = (PROMPTS / "repair.txt").read_text().format(
                pkg=self.pkg, imp=cfg["import_name"], items="\n".join(item(p) for p in chunk)) + OUT_LINE
            m = self.call(self.prefix + [{"role": "user", "content": txt}], f"repair_{ci + 1}", schema(len(chunk)))
            new = []
            if m.get("cut"):
                self.warn(f"repair_{ci + 1}", "stream cut by the server: no repaired probes")
            else:
                try:
                    new = parse_probes(m["content"])
                except (ValueError, KeyError, TypeError) as e:
                    self.warn(f"repair_{ci + 1}", f"response is not valid probe JSON ({type(e).__name__}: {e})")
            byid = {re.sub(r'\W+', '', q["id"].lower()): q for q in new}
            for j, p in enumerate(chunk):
                q = byid.get(re.sub(r'\W+', '', p["id"].lower())) or (new[j] if j < len(new) else None)
                if q:
                    q["key"] = p["key"] + "r"; q["pass"] = p["pass"]; q["repair_of"] = p["key"]
                    with self.lock:
                        repaired.append(q)

        with ThreadPoolExecutor(4) as ex:
            list(ex.map(one, enumerate(chunks)))
        self.res["repair"]["requests"] = len(chunks)
        pd = self.dir / "probes"
        for q in repaired:
            (pd / f"{q['key']}.py").write_text(q["script"])
        self.verify_list(repaired)
        resc = [q["key"] for q in repaired if q["verify"]["verdict"] in DIVERGENT]
        self.res["repair"].update(returned=len(repaired), rescued=resc)
        self.repaired = repaired

    def docjudge(self, cands):
        if not cands:
            return
        docs = packer.docs_for(self.pkg, self.vb)
        sysm = {"role": "system", "content": "You check release documentation against verified behavior changes. Output only JSON matching the schema."}
        def item(p):
            vb = p["verify"].get("vB") or {}
            return (f"--- key: {p['key']}\npublic_api: {p['public_api']}\nin {self.va}: {p['claim_vA']}\n"
                    f"in {self.vb}: {p['claim_vB']}\nprobe script:\n{p['script'][:2500]}\n"
                    f"probe output under {self.vb} (tail):\n{(vb.get('stdout') or '')[-1000:]}\n{(vb.get('stderr') or '')[-500:]}\n")
        txt = (PROMPTS / "docjudge.txt").read_text().format(
            pkg=self.pkg, va=self.va, vb=self.vb, changelog=docs["changelog"], deprecations=docs["deprecations"],
            items="\n".join(item(p) for p in cands))
        rf = json.loads((PROMPTS / "docjudge_schema.json").read_text())
        m = self.call([sysm, {"role": "user", "content": txt}], "docjudge", rf)
        try:
            items = {x["key"]: x for x in json.loads(m["content"])["items"]}
        except (ValueError, KeyError, TypeError) as e:
            self.warn("docjudge", f"response is not valid JSON ({type(e).__name__}: {e}): every divergence falls "
                                  "back to verified_undocumented_divergence")
            items = {}
        for p in cands:
            j = items.get(p["key"], {})
            cq, dq = j.get("changelog_quote", ""), j.get("deprecations_quote", "")
            p["doc"] = {"changelog_quote": cq, "changelog_quote_verified": quote_ok(cq, docs["changelog"]),
                        "deprecations_quote": dq, "deprecations_quote_verified": quote_ok(dq, docs["deprecations"]),
                        "note": j.get("note", ""), "judged": bool(j)}
            if p["verify"]["verdict"] != "divergence":
                p["tier"] = p["verify"]["verdict"]
            elif p["doc"]["changelog_quote_verified"]:
                p["tier"] = "documented_in_changelog"
            elif p["doc"]["deprecations_quote_verified"]:
                p["tier"] = "changelog_gap_in_deprecations"
            else:
                p["tier"] = "verified_undocumented_divergence"

    def evaluate(self):
        gt = GROUND_TRUTH.get((self.pkg, self.va, self.vb))
        if not gt:
            return
        cands = [p for p in self.all_final if p["verify"]["verdict"] in DIVERGENT]
        hits = {t: [] for t in gt["targets"]}
        def one(p):
            att = {}
            for t, (fix, parent) in gt["targets"].items():
                att[t] = {"fix": run_probe(p["script"], fix)["rc"], "parent": run_probe(p["script"], parent)["rc"]}
            p["attribution"] = att
            p["later"] = {v: run_probe(p["script"], v)["rc"] for v in gt["later_releases"]}
        with ThreadPoolExecutor(6) as ex:
            list(ex.map(one, cands))
        for p in cands:
            for t, a in p["attribution"].items():
                if a["fix"] == 0 and a["parent"] not in (0, "timeout"):
                    hits[t].append(p["key"])
        self.res["eval"] = {"target_hits": hits, "recall": sum(bool(v) for v in hits.values()), "n_targets": len(hits)}

    def run(self):
        self.setup()
        self.save()
        if self.mode == "griffe":
            self.res["finished"] = time.strftime("%Y-%m-%d %H:%M:%S UTC", time.gmtime())
            self.save()
            return self.res
        self.generate()
        self.verify_list(self.probes)
        self.save()
        self.repaired = []
        self.repair()
        self.save()
        rescued = {q["repair_of"]: q for q in self.repaired if q["verify"]["verdict"] in DIVERGENT}
        # final list: originals, with a rescued repair replacing its original
        self.all_final = [rescued.get(p["key"], p) for p in self.probes]
        cands = [p for p in self.all_final if p["verify"]["verdict"] in DIVERGENT]
        self.docjudge(cands)
        for p in self.all_final:
            p.setdefault("tier", p["verify"]["verdict"])
        self.evaluate()
        self.res["probes"] = self.probes
        self.res["repaired"] = self.repaired
        self.res["final"] = [p["key"] for p in self.all_final]
        self.res["final_probes"] = self.all_final
        self.res["finished"] = time.strftime("%Y-%m-%d %H:%M:%S UTC", time.gmtime())
        self.save()
        return self.res
