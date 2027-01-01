"""Optional AI Smart Select (BYOK): ask YOUR chosen provider which apps match
a plain-English removal request.

Privacy contract (keep it crystal clear):
- OFF unless the user enables it in Settings and supplies their own key/endpoint.
- Only *tickable* apps are ever sent (active SAFE/CAREFUL, never protected,
  never locked essentials): package name, label, size, tag. No device
  identifiers, no account data, no other apps.
- The model can only *suggest* package names from that candidate list;
  BloatOff re-validates every pick against the same safety rules before
  ticking anything. A hallucinating model cannot select a protected app.

Providers: OpenAI, Anthropic, OpenRouter, any OpenAI-compatible gateway,
or a local server (Ollama / LM Studio / llama.cpp with your own GGUF model).
No second installer: this is a small client inside the main app.
"""
import json
import re
import urllib.request

PROVIDERS = {
    "openai": {"label": "OpenAI", "kind": "openai", "base": "https://api.openai.com/v1",
               "model": "gpt-4o-mini", "needs_key": True},
    "anthropic": {"label": "Anthropic (Claude)", "kind": "anthropic", "base": "https://api.anthropic.com",
                  "model": "claude-3-5-sonnet-20241022", "needs_key": True},
    "openrouter": {"label": "OpenRouter", "kind": "openai", "base": "https://openrouter.ai/api/v1",
                   "model": "openai/gpt-4o-mini", "needs_key": True},
    "custom": {"label": "Custom OpenAI-compatible", "kind": "openai", "base": "",
               "model": "", "needs_key": True},
    "local": {"label": "Local LLM (Ollama / LM Studio / llama.cpp)", "kind": "openai",
              "base": "http://localhost:11434/v1", "model": "llama3.1", "needs_key": False},
}


class AiError(Exception):
    pass


def build_candidates(apps):
    """Only tickable apps may ever leave the PC: active, unlocked, SAFE/CAREFUL."""
    out = []
    for a in apps:
        if a.status != "active" or a.locked or a.category not in ("safe", "careful"):
            continue
        out.append({
            "package": a.package,
            "label": a.pretty_label(),
            "size_mb": round(a.size_kb / 1024, 1),
            "tag": a.category.upper(),
            "reason": (a.reason or "")[:140],
        })
    return out


def build_prompt(request, candidates):
    lines = "\n".join(
        f"- {c['package']} | {c['label']} | {c['size_mb']} MB | {c['tag']} | {c.get('reason', '')}"
        for c in candidates)
    system = ("You select Android bloatware to remove. Reply with ONLY a JSON array of objects "
              '{"package": "<exact package name>", "why": "<one short plain-English sentence: '
              'what this service does and why it matches the request>"} '
              "chosen from the candidate list — no prose outside the JSON, no markdown. "
              "Only include apps the user clearly wants gone. When unsure, leave the app out.")
    user = f"User request: {request}\n\nCandidate apps (package | label | size | tag | description):\n{lines}"
    return system, user


def parse_picks(text, valid_packages):
    """Extract suggested package names from model output; keep only valid ones."""
    return [pkg for pkg, _why in parse_ai_response(text, valid_packages)]


def parse_ai_response(text, valid_packages):
    """Parse the model reply into [(package, why)] — accepts the requested
    [{"package": ..., "why": ...}] objects as well as plain string arrays.
    Only validated candidate packages survive."""
    valid = set(valid_packages)
    out = []
    candidate_text = text or ""
    m = re.search(r"\[.*\]", candidate_text, re.S)
    if m:
        try:
            arr = json.loads(m.group(0))
            if isinstance(arr, list):
                for item in arr:
                    if isinstance(item, dict):
                        name = str(item.get("package", "")).strip()
                        why = str(item.get("why", "")).strip()
                    else:
                        name, why = str(item).strip(), ""
                    if name in valid and name not in [p for p, _w in out]:
                        out.append((name, why))
                if out:
                    return out
        except (ValueError, TypeError):
            pass
    for match in re.finditer(r"[a-zA-Z][a-zA-Z0-9_]*(?:\.[a-zA-Z0-9_]+)+", candidate_text):
        name = match.group(0)
        if name in valid and name not in [p for p, _w in out]:
            out.append((name, ""))
    return out


def _default_post_json(url, headers, payload, timeout=20):
    data = json.dumps(payload).encode("utf-8")
    req = urllib.request.Request(url, data=data, headers=headers, method="POST")
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return json.loads(resp.read().decode("utf-8"))


def call_provider(cfg, system, user, post_json=None):
    """cfg: {provider, base, model, key}. Returns raw assistant text.
    post_json(url, headers, payload) -> dict is injectable for tests."""
    post = post_json or _default_post_json
    preset = PROVIDERS.get(cfg.get("provider", "openai"), PROVIDERS["openai"])
    base = (cfg.get("base") or preset["base"]).rstrip("/")
    model = cfg.get("model") or preset["model"]
    key = cfg.get("key") or ""
    if not base:
        raise AiError("No endpoint set for this provider. Add one in Settings.")
    if preset["needs_key"] and not key:
        raise AiError("No API key set. Add your own key in Settings (BYOK).")
    if not model:
        raise AiError("No model name set. Add one in Settings.")
    try:
        if preset["kind"] == "anthropic":
            headers = {"x-api-key": key, "anthropic-version": "2023-06-01",
                       "content-type": "application/json"}
            payload = {"model": model, "max_tokens": 1024, "temperature": 0,
                       "system": system, "messages": [{"role": "user", "content": user}]}
            data = post(f"{base}/v1/messages", headers, payload)
            blocks = data.get("content") or []
            return "".join(b.get("text", "") for b in blocks if isinstance(b, dict))
        headers = {"content-type": "application/json"}
        if key:
            headers["Authorization"] = f"Bearer {key}"
        payload = {"model": model, "temperature": 0,
                   "messages": [{"role": "system", "content": system},
                                {"role": "user", "content": user}]}
        data = post(f"{base}/chat/completions", headers, payload)
        choices = data.get("choices") or []
        if choices:
            return str((choices[0].get("message") or {}).get("content") or "")
        return ""
    except AiError:
        raise
    except Exception as e:  # noqa: BLE001 - surface provider/network errors verbatim-ish
        raise AiError(f"{preset['label']} request failed: {e}") from e


def ai_select(apps, request, cfg, post_json=None):
    """Full flow: candidates -> prompt -> provider -> validated app picks.
    Returns (selected_apps, info_dict). Raises AiError on provider failure."""
    candidates = build_candidates(apps)
    if not candidates:
        return [], {"candidates_sent": 0}
    system, user = build_prompt(request, candidates)
    text = call_provider(cfg, system, user, post_json=post_json)
    by_pkg = {a.package: a for a in apps}
    parsed = parse_ai_response(text, [c["package"] for c in candidates])
    selected = [by_pkg[p] for p, _w in parsed if p in by_pkg]
    why_map = {p: w for p, w in parsed if p in by_pkg}
    return selected, {"candidates_sent": len(candidates), "raw_reply": (text or "")[:400],
                      "why": why_map}
