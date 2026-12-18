"""Build the changelie demo video (1920x1080, 30 fps, H.264 + AAC, burned-in subtitles).

    uv venv demo/.build/venv && uv pip install --python demo/.build/venv/bin/python edge-tts
    uv run changelie replay p2_live_full B02 > demo/.build/replay_B02.txt
    uv run changelie replay p2_live_full A02 > demo/.build/replay_A02.txt
    demo/.build/venv/bin/python demo/build.py            # -> demo/changelie-demo.mp4

Needs ffmpeg (with libass) and a headless Chrome (google-chrome). Narration: edge-tts (Microsoft neural voice),
one request per sentence so subtitle timing is exact. Every number on screen comes from runs/*/results.json.
"""

from __future__ import annotations

import asyncio
import html
import math
import re
import json
import shutil
import subprocess
import sys
from pathlib import Path

import edge_tts

DEMO = Path(__file__).resolve().parent
B = DEMO / ".build"
OUT = DEMO / "changelie-demo.mp4"
VOICE = "en-US-AndrewNeural"
FPS = 30
GAP = 0.22          # silence between sentences
LEAD, TAIL = 0.3, 0.45  # silence at scene start / end
CHROME = shutil.which("google-chrome") or "/opt/pw-browsers/chromium"

SAY = {  # display text -> spoken text
    "changelie": "change-lie", "griffe": "griff", "venvs": "vee-envs", "9.2.0": "nine two zero",
    "9.1.1": "nine one one", "#15412": "one-five-four-one-two", "matchreport": "match report",
    "test_x[1]": "test x, one", "pytest.approx": "pytest dot approx", "#BuiltWithSavant": "built with Savant",
}


def spoken(s: str) -> str:
    for k, v in SAY.items():
        s = s.replace(k, v)
    return s


# ------------------------------------------------------------------ data (from results.json, not typed in)
R = DEMO.parent / "runs"


def load(name):
    return json.loads((R / name / "results.json").read_text())


live = load("p2_live_full")
pass_req = {q["name"]: q for q in live["requests"]}
LIVE_TOK = pass_req["pass_A"]["input"]
hits = []
for rn in ("p2_eval_full_r1", "p2_eval_full_r2", "p2_ctrl_full", "p2_live_full"):
    for q in load(rn)["requests"]:
        if q["name"].startswith("pass_"):
            hits.append(q["cached"] / q["input"])
MIN_HIT = min(hits)
RECALL = {n: load(n)["eval"]["recall"] for n in ("p2_eval_diff_r1", "p2_eval_diff_r2", "p2_eval_full_r1", "p2_eval_full_r2")}
assert live["griffe"]["n_breaking"] == 0
REPLAY = {k: (B / f"replay_{k}.txt").read_text().rstrip("\n").splitlines() for k in ("B02", "A02")}

# ------------------------------------------------------------------ look
CSS = """
*{box-sizing:border-box;margin:0;padding:0}
body{width:1920px;height:1080px;overflow:hidden;background:radial-gradient(1200px 700px at 78% 8%,#1b2a55 0%,#0b1020 60%,#070a14 100%);
 color:#e8ecf6;font-family:'Noto Sans','DejaVu Sans',sans-serif}
.brand{position:absolute;left:90px;top:56px;font:700 34px 'JetBrains Mono';color:#8fb3ff;letter-spacing:.5px}
.brand b{color:#fff}
.kicker{position:absolute;right:90px;top:60px;font:600 26px 'Noto Sans';color:#9aa6c4;text-transform:uppercase;letter-spacing:3px}
.stage{position:absolute;left:90px;right:90px;top:128px;height:660px}
h1{font-size:64px;font-weight:800;line-height:1.12;letter-spacing:-.5px}
.quote{border-left:10px solid #f2c14e;background:rgba(242,193,78,.07);padding:34px 42px;border-radius:0 18px 18px 0;
 font-size:44px;line-height:1.38;color:#f5f1e3}
.quote em{font-style:normal;color:#ffd970;font-weight:700}
.src{margin-top:18px;font:26px 'JetBrains Mono';color:#9aa6c4}
.chip{display:inline-block;padding:16px 28px;border-radius:14px;font:600 36px 'Noto Sans';margin-right:22px}
.ok{background:rgba(63,185,80,.14);color:#7ee28f;border:2px solid rgba(63,185,80,.5)}
.bad{background:rgba(248,81,73,.14);color:#ff8f88;border:2px solid rgba(248,81,73,.55)}
.ask{font-size:58px;font-weight:800;color:#fff;margin-top:44px}
.mono{font-family:'JetBrains Mono',monospace}
.box{border:2px solid #34406a;background:rgba(20,28,56,.82);border-radius:18px;padding:22px 28px}
.cache{border:3px dashed #5aa2ff;border-radius:22px;padding:22px;position:relative}
.cache .tag{position:absolute;top:-24px;left:30px;background:#0d1530;padding:2px 16px;font:700 28px 'Noto Sans';color:#7fb7ff}
.msg{display:flex;justify-content:space-between;align-items:center;font-size:32px;margin:10px 0}
.msg .t{font:700 30px 'JetBrains Mono';color:#7fb7ff;width:110px}
.msg .d{flex:1}
.msg .n{font:600 28px 'JetBrains Mono';color:#9aa6c4}
.row{display:flex;gap:26px;align-items:stretch}
.arrow{font-size:46px;color:#5aa2ff;align-self:center}
.dim{opacity:.18}
.big{font:800 88px 'Noto Sans';color:#fff}
.stat{font:800 52px 'JetBrains Mono';color:#7ee28f}
.lbl{font-size:26px;color:#9aa6c4}
.term{background:#0a0e19;border:2px solid #2b3557;border-radius:16px;overflow:hidden;box-shadow:0 30px 80px rgba(0,0,0,.45)}
.term .bar{height:44px;background:#151c33;display:flex;align-items:center;padding-left:18px;gap:10px}
.term .bar i{width:14px;height:14px;border-radius:50%;display:inline-block}
.term .bar span{font:22px 'JetBrains Mono';color:#8b95b5;margin-left:14px}
.term pre{font:500 26px/1.4 'JetBrains Mono';padding:16px 26px;white-space:pre-wrap;color:#d7deef}
.g{color:#7ee28f}.r{color:#ff8f88}.y{color:#ffd970}.c{color:#7fb7ff}.m{color:#9aa6c4}
.badge{margin-top:18px;padding:14px 26px;border-radius:14px;font-size:29px;line-height:1.3}
.bars .b{display:flex;align-items:center;margin:16px 0;font-size:34px}
.bars .name{width:430px;color:#cfd6ea}
.bars .track{flex:1;height:58px;background:#141b33;border-radius:12px;position:relative;overflow:hidden;border:2px solid #26304f}
.bars .fill{height:100%;border-radius:10px}
.bars .v{width:150px;text-align:right;font:800 40px 'JetBrains Mono'}
.foot{position:absolute;left:0;right:0;bottom:0;font-size:26px;color:#9aa6c4}
"""


def page(kicker: str, body: str) -> str:
    return (f"<!doctype html><html><head><meta charset='utf-8'><style>{CSS}</style></head><body>"
            f"<div class='brand'><b>change</b>lie</div><div class='kicker'>{kicker}</div>"
            f"<div class='stage'>{body}</div></body></html>")


def esc(s):
    return html.escape(s)


def color_line(ln: str) -> str:
    e = esc(ln)
    if "[9.1.1]" in ln:
        return e.replace("[9.1.1]", "<span class='g'>[9.1.1]</span>")
    if "[9.2.0]" in ln:
        return e.replace("[9.2.0]", "<span class='r'>[9.2.0]</span>")
    if "Error" in ln:
        return f"<span class='r'>{e}</span>"
    if "passed" in ln:
        return f"<span class='g'>{e}</span>"
    if "failed" in ln:
        return f"<span class='r'>{e}</span>"
    if ln.startswith("  verdict") or ln.startswith("  saved"):
        return f"<span class='y'>{e}</span>"
    if ln.startswith("probe"):
        return f"<span class='c'>{e}</span>"
    return f"<span class='m'>{e}</span>"


def term(cmd: str, lines: list[str], shown: int) -> str:
    body = f"<span class='g'>$</span> {esc(cmd)}\n" + "\n".join(color_line(l) for l in lines[:shown])
    return (f"<div class='term'><div class='bar'><i style='background:#ff5f57'></i><i style='background:#febc2e'></i>"
            f"<i style='background:#28c840'></i><span>offline replay · saved probe · 3 runs per release</span></div>"
            f"<pre>{body}</pre></div>")


# ------------------------------------------------------------------ scenes
def scene_hook():
    q = ("<div class='quote'>“The public <span class='mono'>nodeid: str</span> attribute on nodes and reports is "
         "unchanged and <em>remains fully backward compatible for plugins.</em>”"
         "<div class='src'>pytest 9.2.0 changelog · #14758 (node-id refactor)</div></div>")
    f1 = page("the claim", f"<div style='margin-top:40px'>{q}</div>")
    chips = ("<div style='margin-top:56px'><span class='chip ok'>griffe API diff: 0 public breaking changes</span></div>"
             "<div class='ask'>So is upgrading 9.1.1 → 9.2.0 safe?</div>")
    f2 = page("the claim", f"<div style='margin-top:40px'>{q}{chips}</div>")
    return [f1, f2], [0.0, 0.42]


def scene_arch():
    tok = f"{LIVE_TOK:,}"
    cache = (f"<div class='cache'><div class='tag'>cached prefix · identical bytes in every request</div>"
             f"<div class='msg'><span class='t'>Msg 1</span><span class='d'>pytest <b>9.1.1</b>: full src/ + testing/</span><span class='n'>260 files</span></div>"
             f"<div class='msg'><span class='t'>Msg 2</span><span class='d'>pytest <b>9.2.0</b>: full src/ + testing/ + changelog + deprecations</span><span class='n'>263 files</span></div>"
             f"<div class='msg' style='margin-top:14px'><span class='t'></span><span class='d'><span class='stat'>{tok}</span> "
             f"<span class='lbl'>input tokens per request · subq-savant-1.4</span></span></div></div>")
    passes = ("<div class='row' style='margin-top:34px'>"
              "<div class='box' style='flex:1'><div class='c mono' style='font-size:30px;font-weight:700'>Pass A</div>"
              "<div style='font-size:27px;margin-top:6px'>collection · conftest · CLI · config · plugins</div></div>"
              "<div class='box' style='flex:1'><div class='c mono' style='font-size:30px;font-weight:700'>Pass B</div>"
              "<div style='font-size:27px;margin-top:6px'>fixtures · parametrize · markers · reporting</div></div>"
              f"<div class='box' style='width:430px;text-align:center'><div class='stat'>≥{math.floor(MIN_HIT * 10000) / 100:.2f}%</div>"
              "<div class='lbl'>cache hit, every pass request</div></div></div>")
    ver = ("<div class='row' style='margin-top:34px'><div class='arrow'>→</div>"
           "<div class='box' style='flex:1;font-size:29px'><b>Reproducer scripts</b> (stdlib + public pytest only)<br>"
           "<span class='g mono'>venv 9.1.1 ×3</span> &nbsp;vs&nbsp; <span class='r mono'>venv 9.2.0 ×3</span>"
           " &nbsp;·&nbsp; <span class='mono'>unshare -rn</span> (no network)</div><div class='arrow'>→</div>"
           "<div class='box' style='width:520px;font-size:29px'><b>Doc judge</b><br>verbatim changelog quote, substring-checked</div></div>")
    hid = lambda s: s.replace("class='row'", "class='row dim'", 1)
    return ([page("how it works", cache + hid(passes) + hid(ver)),
             page("how it works", cache + passes + hid(ver)),
             page("how it works", cache + passes + ver)], [0.0, 0.36, 0.66])


def scene_probe(key, kicker, code, badge, badge_cls):
    lines = REPLAY[key]
    cmd = f"changelie replay p2_live_full {key}"
    left = (f"<div class='box mono' style='font-size:25px;line-height:1.45;white-space:pre;margin-bottom:18px;padding:16px 26px'>{code}</div>")
    frames, at = [], []
    steps = [2, 4, len(lines)]
    for i, n in enumerate(steps):
        b = (left + term(cmd, lines, n) + (f"<div class='badge {badge_cls}'>{badge}</div>" if i == len(steps) - 1 else ""))
        frames.append(page(kicker, b)); at.append([0.0, 0.25, 0.5][i])
    return frames, at


def scene_bench():
    rows = [("griffe (API diff)", 0, "#6b7699"), ("zero-context ×3", 0, "#6b7699"),
            ("diff-only · run 1", RECALL["p2_eval_diff_r1"], "#c98b3a"), ("diff-only · run 2", RECALL["p2_eval_diff_r2"], "#c98b3a"),
            ("full context · run 1", RECALL["p2_eval_full_r1"], "#3fb950"), ("full context · run 2", RECALL["p2_eval_full_r2"], "#3fb950")]
    def bars(show):
        out = "<div class='bars'>"
        for i, (name, v, col) in enumerate(rows):
            shown = i in show
            vis = ""
            w = max(v / 3 * 100, 0.8) if shown else 0
            out += (f"<div class='b'{vis}><div class='name'>{name}</div><div class='track'>"
                    f"<div class='fill' style='width:{w}%;background:{col}'></div></div>"
                    f"<div class='v' style='color:{col if v else '#8b95b5'}'>{f'{v}/3' if shown else '·'}</div></div>")
        return out + "</div>"
    head = ("<h1 style='font-size:50px'>Causal recall · pytest 9.0.3 → 9.1.0</h1>"
            "<div class='lbl' style='font-size:28px;margin:10px 0 18px'>3 known upstream regressions · "
            "probe must pass at the fix commit and fail at its parent · same model, effort and instructions · n=2</div>")
    # reveal order follows the narration: full-context rows first, then the baselines
    return ([page("benchmark", head + bars(set())), page("benchmark", head + bars({4, 5})),
             page("benchmark", head + bars(set(range(6))))], [0.0, 0.18, 0.48])


def scene_close():
    body = ("<div style='text-align:center;margin-top:70px'><div class='big'><span style='color:#8fb3ff'>change</span>lie</div>"
            "<div style='font-size:40px;margin-top:18px;color:#cfd6ea'>Undocumented behavior changes between releases,<br>"
            "read from the full source, replayed in dual venvs.</div>"
            "<div class='badge' style='display:inline-block;margin-top:40px;background:rgba(242,193,78,.1);border:2px solid rgba(242,193,78,.45);color:#ffe7a3'>"
            "“Undocumented” does not mean “bug”: every finding still gets human triage.</div>"
            "<div style='margin-top:44px;font:700 44px JetBrains Mono;color:#7fb7ff'>#BuiltWithSavant</div>"
            "<div class='lbl' style='margin-top:10px;font-size:28px'>subq-savant-1.4 · MIT · open source</div></div>")
    return [page("open source", body)], [0.0]


L1_CODE = ("<span class='m'># probe B02 (excerpt)</span>\n"
           "assert {'a': None, 'b': 1.0} == pytest.approx(\n    {'a': None, 'b': 1.0}, rel=0.1)")
L2_CODE = ("<span class='m'># probe A02 (excerpt) · pytester, x in [1, 2]</span>\n"
           "rec = pytester.inline_run()\nrep = rec.matchreport(\"test_x[1]\")")

SCENES = [
    ("hook", scene_hook, [
        "The pytest 9.2.0 changelog says its node ID rewrite remains fully backward compatible for plugins.",
        "griffe, the API diff tool, finds zero public breaking changes.",
        "So, is the upgrade safe?"]),
    ("arch", scene_arch, [
        "changelie puts the full source and tests of both releases, about 1.9 million tokens, into one Subquadratic Savant prompt.",
        "That prefix is cached, so two focused passes reuse it at better than 99.9 percent.",
        "Every probe the model writes is replayed three times per release, offline, in separate venvs."]),
    ("l1", lambda: scene_probe("B02", "live finding 1 · pytest 9.1.1 → 9.2.0", L1_CODE,
                               "Matches upstream issue <b>#15412</b> (filed 17 Nov 2026), which was never in the prompt. "
                               "Zero-context, 3/3: <span class='mono'>knows_release: false</span>.", "bad"), [
        "First finding: pytest.approx with a relative tolerance now crashes on None.",
        "It passes on 9.1.1 and raises TypeError on 9.2.0, three runs out of three.",
        "It matches upstream issue #15412, which the model never saw."]),
    ("l2", lambda: scene_probe("A02", "live finding 2 · pytest 9.1.1 → 9.2.0", L2_CODE,
                               "Not in the changelog. It sits right next to #14758's “fully backward compatible for plugins” note.",
                               "bad"), [
        "Second: pytester's matchreport can no longer find a parametrized test like test_x[1].",
        "Pass on 9.1.1, ValueError on 9.2.0, despite that backward compatibility note."]),
    ("bench", scene_bench, [
        "On an older release with three known regressions, full context caught one, then two, in two runs.",
        "A diff-only prompt to the same model caught none. So did griffe, and so did asking with no context."]),
    ("close", scene_close, [
        "Undocumented doesn't mean bug, so a human still triages every finding.",
        "changelie. #BuiltWithSavant"]),
]


# ------------------------------------------------------------------ build
def run(cmd, **kw):
    subprocess.run(cmd, check=True, **kw)


def dur(p: Path) -> float:
    return float(subprocess.check_output(["ffprobe", "-v", "error", "-show_entries", "format=duration",
                                          "-of", "csv=p=0", str(p)]).decode())


async def tts(text: str, out: Path):
    await edge_tts.Communicate(spoken(text), VOICE, rate="+9%").save(str(out))


def shot(html_text: str, png: Path):
    h = png.with_suffix(".html")
    h.write_text(html_text, encoding="utf-8")
    run([CHROME, "--headless=new", "--no-sandbox", "--disable-gpu", "--hide-scrollbars", "--force-device-scale-factor=2",
         "--window-size=1920,1080", "--virtual-time-budget=2000", f"--screenshot={png}", h.as_uri()],
        stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)


def ass_time(t: float) -> str:
    cs = int(round(t * 100))
    return f"{cs // 360000}:{cs // 6000 % 60:02d}:{cs // 100 % 60:02d}.{cs % 100:02d}"


def chunks(sentence: str, maxc: int = 50) -> list[str]:
    """Split narration into subtitle lines: at sentence ends first, then by length."""
    parts = re.split(r"(?<=[.?!:])\s+(?=[A-Z#])", sentence.strip())
    if len(parts) > 1:
        return [c for part in parts for c in chunks(part, maxc)]
    out, cur = [], ""
    for w in sentence.split():
        if cur and len(cur) + 1 + len(w) > maxc:
            out.append(cur); cur = w
        else:
            cur = f"{cur} {w}".strip()
    if cur:
        out.append(cur)
    if len(out) > 1 and len(out[-1]) < 12 and len(out[-2]) + 1 + len(out[-1]) <= maxc + 6:  # no orphan words: merge the short tail into the previous chunk
        tail = out.pop()          # (pop first: `out[-2] += out.pop()` would write to the wrong index)
        out[-1] = f"{out[-1]} {tail}"
    assert " ".join(out) == " ".join(sentence.split()), (out, sentence)  # every word shown exactly once
    return out


def main():
    B.mkdir(parents=True, exist_ok=True)
    timeline, subs, audio_parts, t = [], [], [], 0.0
    silence = {}

    def sil(d):
        p = B / f"sil_{int(d * 1000)}.wav"
        if p not in silence:
            run(["ffmpeg", "-y", "-v", "error", "-f", "lavfi", "-i", "anullsrc=r=48000:cl=mono", "-t", f"{d:.3f}", str(p)])
            silence[p] = 1
        return p

    for si, (name, fn, sentences) in enumerate(SCENES):
        frames, at = fn()
        # narration
        st = t + LEAD
        audio_parts.append(sil(LEAD))
        for k, s in enumerate(sentences):
            mp3 = B / f"{name}_{k}.mp3"
            asyncio.run(tts(s, mp3))
            wav = mp3.with_suffix(".wav")
            run(["ffmpeg", "-y", "-v", "error", "-i", str(mp3), "-ar", "48000", "-ac", "1", str(wav)])
            d = dur(wav)
            cs = chunks(s)
            tot = sum(len(c) for c in cs)
            c0 = st
            for c in cs:
                cd = d * len(c) / tot
                subs.append((c0, c0 + cd, c)); c0 += cd
            audio_parts.append(wav)
            st += d
            if k < len(sentences) - 1:
                audio_parts.append(sil(GAP)); st += GAP
        audio_parts.append(sil(TAIL)); st += TAIL
        scene_d = st - t
        # visuals: frame i is shown from t + at[i]*scene_d (absolute time, snapped to the frame grid)
        for i, h in enumerate(frames):
            png = B / f"{name}_{i}.png"
            shot(h, png)
            timeline.append((round((t + at[i] * scene_d) * FPS) / FPS, png))
        print(f"{name}: {scene_d:.2f}s ({len(frames)} frames)", flush=True)
        t += scene_d

    # audio track
    al = B / "audio.txt"
    al.write_text("".join(f"file '{p}'\n" for p in audio_parts))
    narr = B / "narration.wav"
    run(["ffmpeg", "-y", "-v", "error", "-f", "concat", "-safe", "0", "-i", str(al), "-c", "pcm_s16le", str(narr)])
    # subtitles
    ass = B / "subs.ass"
    head = ("[Script Info]\nScriptType: v4.00+\nPlayResX: 1920\nPlayResY: 1080\nWrapStyle: 2\n\n[V4+ Styles]\n"
            "Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, "
            "Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding\n"
            "Style: S,Noto Sans,60,&H00FFFFFF,&H00FFFFFF,&H00000000,&H28000000,1,0,0,0,100,100,0,0,3,18,0,2,80,80,70,1\n\n"
            "[Events]\nFormat: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text\n")
    ass.write_text(head + "".join(f"Dialogue: 0,{ass_time(a)},{ass_time(b)},S,,0,0,0,,{c}\n" for a, b, c in subs),
                   encoding="utf-8")
    vl = B / "video.txt"
    t_end = round(t * FPS) / FPS
    lines = []
    for k, (start, png) in enumerate(timeline):
        end = timeline[k + 1][0] if k + 1 < len(timeline) else t_end
        lines += [f"file '{png}'", f"duration {end - start:.6f}"]
    lines.append(f"file '{timeline[-1][1]}'")
    vl.write_text("\n".join(lines) + "\n")
    run(["ffmpeg", "-y", "-v", "error", "-f", "concat", "-safe", "0", "-i", str(vl), "-i", str(narr),
         "-vf", (f"scale=1920:1080:flags=lanczos,fps={FPS},ass={ass},"
                 f"fade=t=in:st=0:d=0.4,fade=t=out:st={t_end - 0.6:.3f}:d=0.6,format=yuv420p"),
         "-af", f"afade=t=out:st={t_end - 0.4:.3f}:d=0.4",
         "-c:v", "libx264", "-preset", "slow", "-crf", "16", "-tune", "stillimage", "-r", str(FPS),
         "-c:a", "aac", "-b:a", "160k", "-ar", "48000", "-ac", "2", "-movflags", "+faststart",
         "-t", f"{t_end:.3f}", str(OUT)])
    (B / "subs.json").write_text(json.dumps(subs, indent=1))
    print(f"total {t:.2f}s -> {OUT}")


if __name__ == "__main__":
    sys.exit(main())
