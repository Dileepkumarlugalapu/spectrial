"""Provider-agnostic LLM wrapper using litellm (requires env API key)."""

from __future__ import annotations

import os
from typing import Any


def detect_model() -> str:
    """Resolve model from SPECTRIAL_MODEL or available provider API keys."""
    if explicit := os.environ.get("SPECTRIAL_MODEL"):
        return explicit
    if os.environ.get("ANTHROPIC_API_KEY"):
        return "anthropic/claude-sonnet-4-20250514"
    if os.environ.get("GEMINI_API_KEY"):
        return "gemini/gemini-3-flash-preview"
    if os.environ.get("OPENAI_API_KEY"):
        return "openai/gpt-4o"
    raise RuntimeError(
        "No LLM API key found. Set SPECTRIAL_MODEL and one of "
        "ANTHROPIC_API_KEY, GEMINI_API_KEY, or OPENAI_API_KEY."
    )


def complete_text(
    system_prompt: str,
    user_prompt: str,
    model: str | None = None,
    temperature: float = 0.2,
    response_format: dict[str, Any] | None = None,
) -> str:
    """Call litellm completion with fallback on transient 503/429 errors."""
    import time
    import litellm

    litellm.drop_params = True
    chosen_model = model or detect_model()
    candidates = [chosen_model]
    if chosen_model.startswith("gemini/") and not os.environ.get("SPECTRIAL_MODEL"):
        for fb in (
            "gemini/gemini-3.6-flash",
            "gemini/gemini-3.5-flash",
            "gemini/gemini-3.5-flash-lite",
            "gemini/gemini-3.1-flash-lite",
        ):
            if fb not in candidates:
                candidates.append(fb)

    last_exc: Exception | None = None
    for cand_model in candidates:
        kwargs: dict[str, Any] = {
            "model": cand_model,
            "messages": [
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt},
            ],
            "temperature": temperature,
            "num_retries": 2,
            "timeout": 90,
        }
        if response_format is not None:
            kwargs["response_format"] = response_format
        try:
            resp = litellm.completion(**kwargs)
            return resp.choices[0].message.content or ""
        except Exception as exc:
            msg = str(exc)
            if "503" in msg or "UNAVAILABLE" in msg or "429" in msg:
                last_exc = exc
                time.sleep(5.0)
                continue
            raise
    assert last_exc is not None
    raise last_exc
