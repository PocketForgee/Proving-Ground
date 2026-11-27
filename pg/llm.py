"""Minimal LLM client: Gemini + Groq over REST, with a content-addressed replay cache.

Every response is stored in cache/<sha256>.json keyed by (model, system, prompt).
PG_REPLAY=1 serves only from the cache, so runs are reproducible without API keys.

PG_LLM selects the backend: "live" calls the real models below, "mock" uses the
deterministic mock model (pg/mock): scripted, hand-authored answers that let the
whole pipeline run offline and identically on every machine. The default is
"live" when an API key is configured, otherwise "mock".
"""

import hashlib
import json
import os
import re
import time
import urllib.error
import urllib.request
from pathlib import Path

from env import load_env

load_env()
CACHE = Path(__file__).resolve().parent.parent / "cache"

# Generator models, tried in order. Free tier as of 2026-12: 20 requests/day per model.
GENERATOR_MODELS = ["gemini/gemini-3.5-flash", "gemini/gemini-3.8-flash", "gemini/gemini-3.5-flash-lite"]


MOCK_MODEL = "mock/scripted-fixtures"
MOCK = Path(__file__).resolve().parent / "mock"


class LLMError(RuntimeError):
    pass


def backend() -> str:
    mode = os.environ.get("PG_LLM")
    if mode:
        return mode
    return "live" if os.environ.get("GEMINI_API_KEY") else "mock"


def _mock(system: str, prompt: str) -> str:
    """Deterministic mock model. Dispatches on the pipeline stage the prompt is for."""
    if "Propose" in prompt and "NEW feature ideas" in prompt:
        return (MOCK / "ideas.json").read_text(encoding="utf-8")
    if "reviewing proposed features for novelty" in system:
        return (MOCK / "critic.json").read_text(encoding="utf-8")
    ideas = json.loads((MOCK / "ideas.json").read_text(encoding="utf-8"))["ideas"]
    request = prompt.split("ORIGINAL TASK REQUEST:")[-1]
    slug = next((i["slug"] for i in ideas if f"): {i['title']}\n" in request), None)
    if slug is None:
        raise LLMError("mock model has no scripted answer for this prompt")
    # A scripted first attempt with a known defect exercises the repair loop.
    first = MOCK / "answers" / f"{slug}.attempt1.txt"
    is_repair = prompt.startswith("Your previous answer")
    path = first if first.exists() and not is_repair else MOCK / "answers" / f"{slug}.txt"
    return path.read_text(encoding="utf-8")


def _post(url: str, body: dict, headers: dict, timeout: int) -> dict:
    req = urllib.request.Request(
        url, data=json.dumps(body).encode(),
        headers={"Content-Type": "application/json", "User-Agent": "pg-client", **headers},
    )
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return json.load(r)


def _gemini(model: str, system: str, prompt: str, json_mode: bool) -> str:
    cfg = {"temperature": 0.7}
    if json_mode:
        cfg["responseMimeType"] = "application/json"
    d = _post(
        f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent",
        {
            "systemInstruction": {"parts": [{"text": system}]},
            "contents": [{"role": "user", "parts": [{"text": prompt}]}],
            "generationConfig": cfg,
        },
        {"x-goog-api-key": os.environ["GEMINI_API_KEY"]},
        timeout=300,
    )
    parts = d["candidates"][0]["content"]["parts"]
    return "".join(p.get("text", "") for p in parts if not p.get("thought"))


def _groq(model: str, system: str, prompt: str, json_mode: bool) -> str:
    body = {
        "model": model,
        "messages": [{"role": "system", "content": system}, {"role": "user", "content": prompt}],
        "temperature": 0.7,
    }
    if json_mode:
        body["response_format"] = {"type": "json_object"}
    d = _post(
        "https://api.groq.com/openai/v1/chat/completions", body,
        {"Authorization": "Bearer " + os.environ["GROQ_API_KEY"]}, timeout=300,
    )
    return d["choices"][0]["message"]["content"]


PROVIDERS = {"gemini": _gemini, "groq": _groq}


def _key(model: str, system: str, prompt: str, json_mode: bool) -> str:
    raw = json.dumps([model, system, prompt, json_mode])
    return hashlib.sha256(raw.encode()).hexdigest()


def complete(prompt: str, system: str = "", models=None, json_mode: bool = False,
             tries_per_model: int = 3) -> tuple[str, str]:
    """Return (text, model_used). Cached; falls back across models on errors."""
    if backend() == "mock":
        return _mock(system, prompt), MOCK_MODEL
    models = models or GENERATOR_MODELS
    replay = os.environ.get("PG_REPLAY") == "1"
    CACHE.mkdir(exist_ok=True)

    for model in models:
        path = CACHE / f"{_key(model, system, prompt, json_mode)}.json"
        if path.exists():
            return json.loads(path.read_text(encoding="utf-8"))["text"], model
    if replay:
        raise LLMError("PG_REPLAY=1 and no cached response for this prompt")

    errors = []
    for model in models:
        provider, name = model.split("/", 1)
        for attempt in range(tries_per_model):
            try:
                text = PROVIDERS[provider](name, system, prompt, json_mode)
            except urllib.error.HTTPError as e:
                msg = e.read().decode(errors="replace")
                errors.append(f"{model}: HTTP {e.code} {msg[:300]}")
                if e.code == 429 and "PerDay" in msg:
                    break  # daily quota gone: next model
                if e.code in (429, 500, 503):
                    delay = re.search(r'"retryDelay":\s*"(\d+)', msg)
                    time.sleep(int(delay.group(1)) + 2 if delay else 15 * (attempt + 1))
                    continue
                break  # other 4xx: this model will not work
            except (TimeoutError, urllib.error.URLError, KeyError, IndexError) as e:
                errors.append(f"{model}: {type(e).__name__} {e}")
                continue
            path = CACHE / f"{_key(model, system, prompt, json_mode)}.json"
            path.write_text(json.dumps(
                {"model": model, "system": system, "prompt": prompt, "text": text},
                indent=1), encoding="utf-8")
            return text, model
    raise LLMError("all models failed:\n" + "\n".join(errors[-6:]))


def complete_json(prompt: str, system: str = "", models=None) -> tuple[dict, str]:
    text, model = complete(prompt, system, models, json_mode=True)
    text = text.strip()
    if text.startswith("```"):
        text = text.strip("`").removeprefix("json").strip()
    try:
        return json.loads(text, strict=False), model  # allow raw newlines/tabs in strings
    except json.JSONDecodeError as e:
        # Do not keep a broken answer in the cache, so a retry asks again.
        (CACHE / f"{_key(model, system, prompt, True)}.json").unlink(missing_ok=True)
        raise LLMError(f"{model} returned invalid JSON: {e}") from e
