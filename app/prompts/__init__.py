"""Prompt loading. Each .md file carries a `<!-- prompt_version: X.Y -->` header
that is parsed out (for Langfuse tagging) and stripped from the prompt body."""

from __future__ import annotations

import re
from functools import lru_cache
from pathlib import Path

_DIR = Path(__file__).parent
_VERSION_RE = re.compile(r"<!--\s*prompt_version:\s*([\d.]+)\s*-->")


@lru_cache
def load_prompt(name: str) -> tuple[str, str]:
    """Return (body, version) for prompt file ``<name>.md``."""
    text = (_DIR / f"{name}.md").read_text(encoding="utf-8")
    match = _VERSION_RE.search(text)
    version = match.group(1) if match else "0.0"
    body = _VERSION_RE.sub("", text).strip()
    return body, version
