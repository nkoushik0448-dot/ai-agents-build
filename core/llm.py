"""LLM access via stdlib HTTP. Key comes from the environment only —
never hard-coded, never asked for in chat. No key -> mock drafter.

Set ONE of: OPENROUTER_API_KEY, OPENAI_API_KEY or ANTHROPIC_API_KEY
(see .env.example). Optional: LLM_PROVIDER=openrouter|openai|anthropic
to force a provider when several keys exist; LLM_MODEL to override the
default model name. OpenRouter default model: openai/gpt-4o-mini
(cheap; swap LLM_MODEL to compare Claude/Gemini/Llama on the same key).
"""
from __future__ import annotations

import json
import os
import sys
import urllib.request

sys.path.insert(0, "/opt/muse/skills/custom-connector-setup/bin")


_KEYS = {"openrouter": "OPENROUTER_API_KEY",
         "openai": "OPENAI_API_KEY",
         "anthropic": "ANTHROPIC_API_KEY"}


_vault_ok: bool | None = None


def _vault_openrouter() -> bool:
    """True once Koushik adds his OpenRouter key via secure entry
    (registered as custom.openrouter). Surrogate only; no secret here."""
    global _vault_ok
    if _vault_ok is None:
        try:
            from dynamic_credentials import dynamic_credential_entry
            dynamic_credential_entry("custom.openrouter")
            _vault_ok = True
        except Exception:
            _vault_ok = False
    return _vault_ok


def available() -> str | None:
    forced = os.environ.get("LLM_PROVIDER", "").strip().lower()
    if forced in _KEYS:
        if os.environ.get(_KEYS[forced]):
            return forced
        return "openrouter" if forced == "openrouter" and _vault_openrouter() else None
    for provider, var in _KEYS.items():
        if os.environ.get(var):
            return provider
    return "openrouter" if _vault_openrouter() else None


def complete(system: str, user: str, max_tokens: int = 700) -> tuple[str, str]:
    """Returns (text, provider). Raises if no key is configured."""
    provider = available()
    if provider in ("openai", "openrouter"):
        is_or = provider == "openrouter"
        default_model = "openai/gpt-4o-mini" if is_or else "gpt-4o-mini"
        url = ("https://openrouter.ai/api/v1/chat/completions" if is_or
               else "https://api.openai.com/v1/chat/completions")
        key_var = "OPENROUTER_API_KEY" if is_or else "OPENAI_API_KEY"
        body = json.dumps({
            "model": os.environ.get("LLM_MODEL", default_model),
            "messages": [{"role": "system", "content": system},
                         {"role": "user", "content": user}],
            "max_tokens": max_tokens,
        }).encode()
        headers = {"Content-Type": "application/json"}
        env_key = os.environ.get(key_var)
        if env_key:
            headers["Authorization"] = f"Bearer {env_key}"
        req = urllib.request.Request(url, data=body, headers=headers)
        if not env_key and is_or:
            from dynamic_credentials import add_surrogate_to_request
            add_surrogate_to_request(req, "custom.openrouter",
                                     allowed_hosts=["openrouter.ai"])

        class _NoRedirect(urllib.request.HTTPRedirectHandler):
            def redirect_request(self, *args):
                raise RuntimeError("redirect refused, verify the endpoint")

        opener = (urllib.request.urlopen if env_key else
                  urllib.request.build_opener(_NoRedirect()).open)
        with opener(req, timeout=60) as r:
            data = json.loads(r.read())
        return data["choices"][0]["message"]["content"].strip(), provider
    if provider == "anthropic":
        body = json.dumps({
            "model": os.environ.get("LLM_MODEL", "claude-sonnet-4-5"),
            "system": system, "max_tokens": max_tokens,
            "messages": [{"role": "user", "content": user}],
        }).encode()
        req = urllib.request.Request(
            "https://api.anthropic.com/v1/messages", data=body,
            headers={"Content-Type": "application/json",
                     "x-api-key": os.environ["ANTHROPIC_API_KEY"],
                     "anthropic-version": "2023-06-01"})
        with urllib.request.urlopen(req, timeout=60) as r:
            data = json.loads(r.read())
        return "".join(b.get("text", "") for b in data["content"]).strip(), provider
    raise RuntimeError("No LLM API key in environment (OPENROUTER_API_KEY / OPENAI_API_KEY / ANTHROPIC_API_KEY)")
