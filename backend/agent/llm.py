"""
Shared Groq LLM access for the agent and its tools.

The model name lives in the GROQ_MODEL environment variable so it can be
changed without touching code. Groq retires models from time to time - the
project was previously pinned in source to ``gemma2-9b-it``, which has since
been decommissioned, and every chat request failed.

The default, ``openai/gpt-oss-20b``, is a current Groq production model that
supports tool calling.
"""

import logging
import os
from typing import Optional

from langchain_groq import ChatGroq

logger = logging.getLogger(__name__)

DEFAULT_GROQ_MODEL = "openai/gpt-oss-20b"


class LLMUnavailable(RuntimeError):
    """Raised when no Groq API key is configured."""


def get_model_name() -> str:
    """The Groq model to use, from GROQ_MODEL or the default."""
    return os.getenv("GROQ_MODEL") or DEFAULT_GROQ_MODEL


def get_api_key() -> Optional[str]:
    """The configured Groq key, or None if it is missing or a placeholder."""
    key = (os.getenv("GROQ_API_KEY") or "").strip()
    if not key or key == "your_groq_api_key_here":
        return None
    return key


def is_configured() -> bool:
    """Whether a usable Groq API key is present."""
    return get_api_key() is not None


def get_llm(temperature: float = 0.3, max_tokens: int = 2048) -> ChatGroq:
    """Build a ChatGroq client for the configured model.

    Raises:
        LLMUnavailable: if GROQ_API_KEY is not set.
    """
    key = get_api_key()
    if key is None:
        raise LLMUnavailable(
            "GROQ_API_KEY is not set. Add it to backend/.env to use the AI chat."
        )
    return ChatGroq(
        model=get_model_name(),
        temperature=temperature,
        max_tokens=max_tokens,
        api_key=key,
    )


def complete(prompt: str, temperature: float = 0.4, max_tokens: int = 512) -> Optional[str]:
    """Run a one-shot prompt and return the text, or None if the call fails.

    Tools use this for optional enrichment (summaries, suggestions), so a
    failure here must never break the tool - the caller falls back to a
    deterministic result instead.
    """
    try:
        response = get_llm(temperature=temperature, max_tokens=max_tokens).invoke(prompt)
    except Exception:
        logger.warning("LLM call failed; falling back to a static result", exc_info=True)
        return None

    content = getattr(response, "content", None)
    return message_text(content)


def message_text(content) -> Optional[str]:
    """Flatten LangChain message content to plain text.

    Newer models can return a list of content blocks rather than a string.
    """
    if content is None:
        return None
    if isinstance(content, str):
        return content.strip() or None
    if isinstance(content, list):
        parts = []
        for block in content:
            if isinstance(block, str):
                parts.append(block)
            elif isinstance(block, dict) and isinstance(block.get("text"), str):
                parts.append(block["text"])
        joined = "".join(parts).strip()
        return joined or None
    return str(content).strip() or None
