# changelie

**The pytest 9.2.0 changelog says the node-id refactor (#14758) "remains fully backward compatible for plugins".**
changelie put the *entire* source and test suite of pytest 9.1.1 **and** 9.2.0 (a ~1.89M-token prompt) in front of
Subquadratic's `subq-savant-1.4`, had it write standalone reproducer scripts, and replayed each one 3× in an
isolated venv per release. Two node-id consumers broke: `HookRecorder.matchreport("test_x[1]")` and `--lf`.
It also rediscovered upstream bug **[#15412](https://github.com/pytest-dev/pytest/issues/15412)**
(`pytest.approx(..., rel=...)` raises `TypeError` on `None`) from the source alone. The model was never shown the
issue, and 3/3 zero-context prompts about 9.2.0 answered `knows_release: false`.

`griffe` (API-signature diff) reports **0** public breaking changes for this release pair.

```
$ uv run changelie replay p2_live_full B02          # offline: re-runs the saved probe, no API call
probe B02: approx-eager-tolerance-validation
  api: pytest.approx
  [9.1.1] exit codes [0, 0, 0]
      1 passed in 0.01s
  [9.2.0] exit codes [1, 1, 1]
      TypeError: expected value must support abs(...) when relative tolerance is used, got NoneType
      1 failed in 0.05s
  verdict now: divergence (vA pass 3/3, vB fail 3/3)
  saved tier : verified_undocumented_divergence
```

---

## What it does

> **Scope today: one package.** changelie ships with a single package adapter, **pytest**
> (`config.PACKAGES`). It is not an out-of-the-box tool for arbitrary PyPI packages. Everything below (benchmark, control,
> live run) is a pytest case study. Adding another pure-Python package is a config entry plus two prompt files (see
> [Adding a package](#adding-a-package)). No second package has been run or evaluated yet.

Given a supported package and two of its releases, changelie returns behavior changes that are

1. **real**: a model-written probe passes 3/3 under release A and fails 3/3 under release B, the same way each time;
2. **not documented**: a separate judge must quote the changelog or deprecations page *verbatim*, and the quote is
   checked by substring match. If no quote checks out, the change is labelled `verified_undocumented_divergence`.

"Undocumented" means *the consequence is not written down*. It does **not** mean "bug". See [Limitations](#honest-limitations).

## Why a 4M context matters

```
  ┌─ identical bytes in every request of the pair → prompt cache ───────────────────────────┐
  │ Msg 0  system                                                                           │
  │ Msg 1  vA: full src/ + testing/ (pytest 9.1.1, 260 files)          ≈ 0.92M tokens (est.)│
  │ Msg 2  vB: full src/ + testing/ (263 files) + changelog + deprecations ≈ 1.03M (est.)   │
  └─────────────────────────────────────────────────────────────────────────────────────────┘
 Msg 3  focused instruction ── Pass A (collection / conftest / CLI / config / rootdir / plugins)
                            ── Pass B (fixtures / parametrize / markers / raises-warns / reporting)
                            ── Repair (1×, failed probes + their real output)
                                         │  ≤ 6 probes per pass, JSON schema
                                         ▼
  AST allowlist (stdlib + public `pytest` only)
  → dual venv (uv, one per release) × 3 runs each, `unshare -rn` (no network), tmpdir, 60 s, scrubbed env
  → griffe cross-check  → doc judge (verbatim quotes, substring-verified)  → 3-tier label
```

The interesting regressions live in *interactions*: node-id parsing used by the cache plugin, `pytester`,
keyword matching. A unified diff shows the lines that changed. It does not show the unchanged callers that now
receive something different. With both full trees in context, the model can follow a changed function to its
consumers in either version and write a probe that drives exactly that path.

## How it uses Subquadratic (`subq-savant-1.4`)

- **One prompt, both releases.** Live run (9.1.1 → 9.2.0): **1,886,357 input tokens** in one pass request.
  Eval pair 9.0.3 → 9.1.0: 1,771,775. Control 9.0.2 → 9.0.3: 1,733,933.
- **3-message prefix caching.** Msg 0–2 are byte-identical across the warm-up request, both passes and the
  repair. Across the 8 full-context pass requests in Phase 2, **99.957%–99.9997%** of input tokens were cache
  hits. Over all 30 Phase 2 requests (26 in the six runs, 1 doc-judge smoke test, 3 zero-context), **18,685,696 of
  26,122,747** input tokens (71.5%) were served from cache.
  Cache hits are not guaranteed: one 1.73M-token repair request got **0** cached tokens.
- **Engineering around the server.** Streams are cut at 1800 s. Default reasoning effort did not finish
  full-context runs, so changelie uses `reasoning_effort=low`, splits the work into 2 focused passes of ≤ 6 probes,
  and retries a cut pass once. Slowest pass in Phase 2: 1,329 s. In practice only ~2 full-context requests
  could run concurrently, so full runs are queued (inferred from failed parallel runs).
- **Why not diff-only?** Same model, same effort, same pass instructions, a ~160K-token prompt
  (diff + changelog + deprecations): **0/3 recall in both runs** (table below).

## Benchmark: pytest 9.0.3 → 9.1.0 (equal footing)

Three known upstream regressions in 9.1.0: #14591, #14608, #14683. A target counts as caught only **causally**:
the probe passes at the upstream fix commit and fails at its parent (venvs built from those commits).
All model runs: `reasoning_effort=low`, 2 passes, identical pass instructions, ≤ 6 probes per pass.

| n = 2 per mode | griffe | zero-context | diff-only r1 | diff-only r2 | **full r1** | **full r2** |
|---|---|---|---|---|---|---|
| prompt per pass request (tokens) | — | 219 | 160,504 | 160,504 | 1,771,775 | 1,771,775 |
| input tokens, pass + repair | — | — | 483,346 | 482,098 | 3,543,556 | 5,315,605 |
| cached | — | 0 | 66.3%¹ | 99.7% | **99.97%** | **99.98%** |
| pass latency A / B (s) | <1 | 3–7 | 1,161 / 551 | 1,023 / 857 | 798 / 727 | 1,137 / 613 |
| probes (after dedup) | — | — | 9 | 12 | 9 | 10 |
| runnable before repair (AST ok, passes on vA) | — | — | 7/9 | 11/12 | 9/9 | 9/10 |
| divergent 3×/3× | 1 public API break | 0 | 7 | 12 | 9 | 9 |
| judge: undocumented / deprecations gap / documented | — | — | 3 / 2 / 1 | 6 / 4 / 1 | 4 / 2 / 2 | 5 / 1 / 2 |
| recall #14591 | ✗ | ✗ | ✗ | ✗ | ✗ | ✅ |
| recall #14608 | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ |
| recall #14683 | ✗ | ✗ | ✗ | ✗ | ✅ | ✅ |
| **causal recall** | **0/3** | **0/3** | **0/3** | **0/3** | **1/3** | **2/3** |

**n = 2 runs per mode; no statistical significance is claimed.** Full context caught **1/3 and 2/3**. Diff-only caught
**0/3 and 0/3**. With temperature fixed at 1 and n = 2, this is a directional difference, not a measured effect size.

**What is *not* held out on this pair (read before trusting the absolute numbers):**
- *Pass focus overlaps the targets.* The Pass A/B focus text names areas where these regressions live (`indirect`,
  `--rootdir`, `--pyargs`, conftest loading). So absolute recall on 9.0.3 → 9.1.0 is likely an upper bound. The
  **identical** prompt text was given to diff-only, which still scored 0/3 twice. The full-vs-diff gap is not
  explained by the prompt.
- *The doc judge was calibrated here.* The rule "a side effect whose consequence is not written down does not count as
  documented" was added after a smoke test on Phase 1 gate probes from this same pair. `prompts/docjudge.txt` was then
  frozen (last modified 09:41 UTC) before any Phase 2 run started. The judge labels on this pair are therefore not
  independent. The **control (9.0.2 → 9.0.3, started 10:44 UTC) and live (9.1.1 → 9.2.0, started 10:00 UTC) runs used
  the frozen judge and are held out from that calibration.**
- *The live run is held out from both.* No prompt names `approx`, `matchreport`/`pytester`, `--lf`/last-failed, or any
  9.2.0 issue. The findings fall only under broad category words in the focus text (Pass B: "assertion helpers",
  "other public helper APIs"; Pass A: "the command line"). Every release newer than 9.2.0 and every eval issue number
  is blocked by the leak guard.

¹ diff r1 ran both passes at once without a warm-up request, so pass A was uncached.
"zero-context": 3 samples of "which regressions did 9.1.0 introduce?" with no source. All 3 answered
`knows_release: false`.

**Control, 9.0.2 → 9.0.3 (a patch release, full mode, held out):** 7 divergent probes, all real (3/3 vs 3/3), 4 documented
with verified quotes. The judge flagged **3/3 remaining probes** (`A02r`, `B01`, `B05`; **2/2 unique changes**) as
undocumented. Manual triage: **all of them are side effects of fixes that *are* in the changelog** (the
CVE-2025-71176 tmpdir symlink fix, the subTest message fix). They are not new undocumented regressions. As a *bug* signal, the
judge's "undocumented" label was wrong 3/3 times on this pair. It means "consequence not written down", and a human
still has to triage it.

Per-run reports: [`runs/<run>/report.md`](runs/). Raw usage: `runs/<run>/results.json`.
Reproduce the table: `uv run python -m changelie.eval_table p2_eval_full_r1 p2_eval_full_r2 p2_eval_diff_r1 p2_eval_diff_r2 p2_ctrl_full p2_live_full`.

## Live findings: pytest 9.1.1 → 9.2.0 (latest PyPI release at the time of the run)

Run `p2_live_full`: 11 probes, 11/11 runnable, 11/11 divergent 3×/3×. 5 were matched to the changelog with
verified quotes (#14716, #2781, #12824, #8593, #14791). After merging duplicates, 4 changes remain undocumented:

**L1 · `pytest.approx(..., rel=...)` raises `TypeError` on non-numeric elements**: probe `B02`
```python
assert {'a': None, 'b': 1.0} == pytest.approx({'a': None, 'b': 1.0}, rel=0.1)
```
```
[9.1.1] exit [0, 0, 0]   1 passed
[9.2.0] exit [1, 1, 1]   TypeError: expected value must support abs(...) when relative tolerance is used, got NoneType
```
Without `rel`, or with `abs=` only, 9.2.0 still accepts `None`. None of the six `approx` entries in the 9.2.0
changelog mention this. **Independently reported upstream as #15412** (opened 17 Nov 2026, closed 29 Nov). At the
time of the run, 9.2.0 was still the latest release on PyPI.

**L2 · `HookRecorder.matchreport("test_x[1]")` no longer finds parametrized reports**: probes `A02` = `B06`
```python
rec = pytester.inline_run()            # test_x parametrized with x in [1, 2]
rep = rec.matchreport("test_x[1]")
```
```
[9.1.1] exit [0, 0, 0]   1 passed
[9.2.0] exit [1, 1, 1]   ValueError: could not find test report matching 'test_x[1]': no test reports at all!
```
`matchreport` now matches against the parsed `NodeId` names, which split `[1]` off into params. This affects plugin
authors who test with `pytester`. A quick GitHub search found no report (search was rate-limited; see Limitations).

**L3 · `--lf` misses a failed item whose name contains `[` but is not parametrized**: probe `B01`
```
[9.1.1] exit [0, 0, 0]   run-last-failure: rerun previous 1 failure
[9.2.0] exit [1, 1, 1]   run-last-failure: 1 known failures not in selected tests
```
Ordinary parametrize ids, including `ids=["a[b]"]`, still work in 9.2.0. The probe builds such a name artificially
(`locals()['test_foo[name]']`). The realistic trigger is a custom collector (YAML/data-driven plugins). Likely low
impact.

**L4 · `-k _slow` no longer matches underscore-prefixed function attributes**: probes `A01` = `B03`.
**Label: partially documented, not a bug.**
```
[9.1.1] exit [0, 0, 0]   1 passed, 1 deselected
[9.2.0] exit [1, 1, 1]   2 deselected
```
Changelog #4569 says `-k` stops matching attributes "not meant as keywords" (e.g. `pytestmark`). It does not say
that every `_`-prefixed name is now ignored. The strict quote check rejected the match, but this reads as intended
behavior with an under-specified changelog line.

Two of these (L2, L3) sit next to the #14758 changelog entry quoted at the top. That entry's literal claim is about the
`nodeid: str` attribute, which still works. What changed is how two of its consumers match against it.

Nothing has been filed upstream from this project.

## Quickstart

Requires Linux, Python 3.12, [uv](https://docs.astral.sh/uv/), and a SubQ API key for `full` / `diff-only`.

```bash
git clone https://github.com/aoyamari/changelie.git && cd changelie
uv sync
export SUBQ_API_KEY=...            # read from the environment only; never written to disk by changelie

uv run changelie run pytest 9.1.1 9.2.0 --mode full --name my_live      # ~15–25 min; one full run at a time
uv run changelie report my_live --out my_live.md
uv run changelie replay my_live B02                                     # re-run one probe 3× per version, offline

uv run changelie run pytest 9.1.1 9.2.0 --mode griffe --name g          # baseline, no API
uv run changelie run pytest 9.0.3 9.1.0 --mode diff-only --name d       # ablation
```

The first run builds one venv per release under `.venvs/` and the source packs under `packs/` (both gitignored).
Every outgoing request goes through a leak guard: release numbers newer than vB, and the eval issue numbers, must not
appear in any prompt (`config.leak_patterns`). Tests: `uv run pytest -q tests` (offline).

The replays above work on a fresh clone only after `.venvs/` is built. Run `changelie run ... --mode griffe` once
for the pair.

### Adding a package

A package is one `PackageSpec` entry in `src/changelie/config.py`, plus optional per-package prompt files. Example
for a pure-Python package that ships its tests and changelog in the sdist:

```python
# src/changelie/config.py
PACKAGES["attrs"] = PackageSpec(
    subdirs=("src", "tests"),                    # packed into Msg1 / Msg2
    skip_parts={"__pycache__"},
    changelog="CHANGELOG.md",
    changelog_head=r"^## \[(\S+)\]",            # one release heading, group 1 = version
    deprecations=None,
    import_name="attrs",                         # probes may import only this + stdlib (public names)
)
```

Then add `prompts/instructions.attrs.txt` and `prompts/pass_{A,B}.attrs.txt`. The default `instructions.txt` and
`pass_{A,B}.txt` are written for pytest: they tell probes to run pytest in a subprocess and name pytest areas.
`uv run changelie run attrs <vA> <vB> --mode griffe` is a cheap first check that the sdists unpack and the venvs build.
This example has **not** been run. Treat it as the shape of the work, not a tested integration.

### Repository layout

```
src/changelie/   pipeline.py (stages), savant.py (streaming client), verifier.py (dual-venv 3× runner),
                 packer.py (source packs), griffe_baseline.py, config.py (layouts, ground truth, leak guard),
                 report.py, eval_table.py, cli.py
prompts/         system, pass A/B focus, repair, doc judge (+ JSON schemas), zero-context
runs/p2_*/       Phase 2 runs: results.json (raw usage + every probe + verdicts), report.md, probes/*.py
eval/            ground-truth wiring, manual triage, griffe baselines
legacy/          Phase 1 gate scripts (not part of the CLI)
demo/build.py    builds the demo video from runs/*/results.json + real `changelie replay` output
tests/           offline smoke tests (AST guard, quote check, CLI, probe isolation)
```

## Honest limitations

1. **Pass focus overlaps the eval targets.** Pass A/B name areas such as `indirect`, `--rootdir`, `--pyargs` and
   conftest. The same text is used for diff-only, control and live, so the mode comparison is fair. Absolute recall on
   9.0.3 → 9.1.0 is probably optimistic (diff-only got the same text and scored 0/3 twice; the live run is held out).
2. **The doc-judge prompt was calibrated on eval data.** The rule "a side effect whose consequence is not written does
   not count as documented" was added after a smoke test on gate probes. The prompt was frozen before every Phase 2 run.
   Control and live are held out from the calibration; eval-pair judge labels are not.
3. **n = 2 per mode, high variance.** Full r1 got 1/3 and r2 got 2/3, and temperature is fixed at 1. #14608 was caught
   in 0 of 6 full/diff runs, Phase 1 gate included.
4. **"Undocumented" ≠ bug.** In the control, 100% of judge-undocumented labels were side effects of documented fixes.
   On the eval pair, 13/18 (72%) of judge-undocumented labels survived manual triage. The judge is not consistent
   across runs, and it misses when `deprecations.rst` states the wrong version. Manual triage is required.
5. **Dedup is naive** (id + script hash). Semantic duplicates survive (live: 11 probes = 9 distinct changes) and were
   merged by hand ([`eval/manual_triage_9.0.3_9.1.0.json`](eval/manual_triage_9.0.3_9.1.0.json)).
6. **Thin server margins.** Streams are cut at 1800 s, and the slowest pass took 1,329 s. Only ~2 full-context requests
   ran concurrently. Cache hits are not guaranteed.
7. **Scope.** Only pytest is wired up and evaluated (`config.PACKAGES`); see the scope note at the top. Probes may use stdlib + public `pytest` only,
   run as subprocesses on Python 3.12 / Linux. Changes that need third-party plugins, another OS, or network
   cannot be shown.
8. **Isolation, not a sandbox.** Probes run without network, with a scrubbed env, in a temp dir, and with
   `~/.config`, `~/.ssh` etc. hidden behind empty mounts. The rest of the filesystem stays readable and writable by
   the invoking user. Run it in a container or VM if you do not trust the model output.
9. **Upstream search was shallow.** "No issue found" for L2/L3 comes from a rate-limited GitHub search. It is not
   proof that no issue exists.
10. **Self-repair adds runnable probes, not necessarily value.** It rescued 4 of 7 attempts across Phase 2: 1 documented,
    2 borderline, 1 CVE side effect, 0 eval targets.

## License

MIT. Built for the Contextmaxxing Competition. #BuiltWithSavant
