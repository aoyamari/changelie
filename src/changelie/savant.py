"""Minimal SubQ Savant client (OpenAI-compatible chat completions, streaming).

The key is read from the SUBQ_API_KEY env var (set it in your shell; never commit it)
and is never printed, logged, or written anywhere.
"""

from __future__ import annotations

import json
import os
import time
from pathlib import Path

import requests

API = "https://api.subq.ai/v1/chat/completions"
MODEL = "subq-savant-1.4"
PROJECT = Path(__file__).resolve().parents[2]
RUNS = PROJECT / "runs"


DEFAULT_EFFORT = "low"  # server cuts streams at 1800 s; default effort did not finish full-context runs


def effort() -> str | None:
    e = os.environ.get("CL_EFFORT", DEFAULT_EFFORT)
    return None if e in ("", "default") else e


def chat(messages: list[dict], run_name: str, response_format: dict | None = None,
         timeout: float = 1800, retries: int = 120, runs_dir: Path | None = None) -> dict:
    """Send one request; save raw SSE + meta (usage, latency) under <runs_dir>/<run_name>.*

    meta["cut"] is True when the stream ended without usage/[DONE] (server-side cut)."""
    rd = runs_dir or RUNS
    key = os.environ["SUBQ_API_KEY"]
    body = {"model": MODEL, "messages": messages, "temperature": 1, "stream": True,
            "stream_options": {"include_usage": True}}
    if response_format:
        body["response_format"] = response_format
    if effort():
        body["reasoning_effort"] = effort()
    rd.mkdir(parents=True, exist_ok=True)
    for attempt in range(retries):
        t0 = time.time()
        try:
            r = requests.post(API, json=body, stream=True, timeout=timeout,
                              headers={"Authorization": f"Bearer {key}", "Content-Type": "application/json"})
        except requests.RequestException as e:
            if attempt == retries - 1:
                raise
            time.sleep(15 + 10 * attempt)
            continue
        meta = {"run": run_name, "model": MODEL, "attempt": attempt, "status": r.status_code,
                "headers_s": round(time.time() - t0, 3), "request_id": r.headers.get("x-request-id"),
                "req_chars": sum(len(m["content"]) for m in messages),
                "reasoning_effort": effort()}
        if r.status_code in (429, 502, 503, 504) and attempt < retries - 1:
            (rd / f"{run_name}.retry.log").open("a").write(
                f"{time.strftime('%H:%M:%S')} attempt={attempt} status={r.status_code} {r.text[:300]}\n")
            time.sleep(min(60.0, float(r.headers.get("retry-after", 10)) + 10 * attempt))
            continue
        if r.status_code != 200:
            meta["error"] = r.text[:2000]
            (rd / f"{run_name}.meta.json").write_text(json.dumps(meta, indent=1))
            raise RuntimeError(f"{run_name}: HTTP {r.status_code}: {r.text[:300]}")
        content, usage, finish, first_data, first_content, done = [], None, None, None, None, False
        stream_error = None
        with open(rd / f"{run_name}.sse", "w") as f:
          try:
            for line in r.iter_lines(decode_unicode=True):
                if not line:
                    continue
                now = time.time() - t0
                f.write(f"{now:.3f} {line}\n")
                if "[DONE]" in line:
                    done = True
                if not line.startswith("data:") or "[DONE]" in line:
                    continue
                first_data = first_data or now
                j = json.loads(line[5:])
                if j.get("usage"):
                    usage = j["usage"]
                for ch in j.get("choices", []):
                    d = ch.get("delta", {})
                    if d.get("content"):
                        first_content = first_content or now
                        content.append(d["content"])
                    finish = ch.get("finish_reason") or finish
          except requests.RequestException as e:
            stream_error = type(e).__name__
        meta.update(first_data_s=round(first_data or 0, 3), first_content_s=round(first_content or 0, 3),
                    elapsed_s=round(time.time() - t0, 3), usage=usage, finish=finish,
                    done=done, cut=not (done and usage), stream_error=stream_error)
        text = "".join(content)
        (rd / f"{run_name}.content.txt").write_text(text)
        (rd / f"{run_name}.meta.json").write_text(json.dumps(meta, indent=1))
        meta["content"] = text
        return meta
    raise RuntimeError("retries exhausted")
