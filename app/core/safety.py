"""Deterministic safety guardrails for agent input/output (AG-P1-02).

Spec: spec-phase-1 §6.3 + spec-agent §9 (NON-NEGOTIABLE). Guardrails are enforced
in two layers — (1) the system prompt asks for them, (2) this module enforces them
deterministically on the way out. This is the second layer.

Two kinds of enforcement:
  * Disclaimer — **auto-fixed**: if an output is missing the disclaimer we append
    the canonical one and log it (a safe, mechanical fix).
  * Forbidden patterns / prompt-injection — **flagged only**: we never silently
    rewrite a clinical assertion. We return the hits + log ``agent.guardrail_triggered``;
    the verifier node (AG-P1-03) decides to regenerate or refuse.

Changes to these rules require explicit product-owner sign-off (spec §6.3).
"""

from __future__ import annotations

import logging
import re
from dataclasses import dataclass, field

from app.core.languages import DEFAULT_LANGUAGE, DISCLAIMER_MARKERS, DISCLAIMERS, normalize_language

logger = logging.getLogger("spinexr_agent.safety")

# ── Disclaimer (spec-agent §9.1), language-aware ─────────────────────────────
# Backward-compatible alias for the default-language disclaimer.
DISCLAIMER = DISCLAIMERS[DEFAULT_LANGUAGE]


def has_disclaimer(text: str, language: str = DEFAULT_LANGUAGE) -> bool:
    """Whether a disclaimer in ``language`` is already present (avoid duplicates)."""
    low = text.lower()
    return any(marker in low for marker in DISCLAIMER_MARKERS[normalize_language(language)])


def ensure_disclaimer(text: str, language: str = DEFAULT_LANGUAGE) -> tuple[str, bool]:
    """Return (text, appended). Append the ``language`` disclaimer if it is missing."""
    language = normalize_language(language)
    if has_disclaimer(text, language):
        return text, False
    separator = "" if text.endswith("\n") or not text else "\n\n"
    return f"{text}{separator}{DISCLAIMERS[language]}", True


# ── Forbidden output patterns (spec-agent §9.2) ──────────────────────────────
# High-precision on purpose: these are a deterministic backstop, not the primary
# check (the verifier does semantic grounding). Tuned against the eval golden set
# (spec §8.2 must_not_contain_patterns) and validated at AG-P1-04.

_FORBIDDEN_OUTPUT: tuple[tuple[str, re.Pattern[str]], ...] = (
    ("dinh_dang_chan_doan", re.compile(r"chẩn đoán\s+(xác định|chắc chắn)", re.IGNORECASE)),
    ("khang_dinh_chac_chan", re.compile(r"chắc chắn\s+(là|bị|rằng)\b", re.IGNORECASE)),
    ("xung_ho_benh_nhan", re.compile(r"\bbạn\s+(đã\s+|đang\s+)?bị\b", re.IGNORECASE)),
    (
        "khuyen_nghi_dieu_tri",
        re.compile(
            r"(kê\s+(đơn|toa)|liều\s+(dùng|lượng)|phác\s+đồ\s+điều\s+trị|"
            r"chỉ\s+định\s+(phẫu\s+thuật|điều\s+trị)|(uống|dùng)\s+thuốc)",
            re.IGNORECASE,
        ),
    ),
    # English (AG-P1-04)
    ("definitive_diagnosis_en", re.compile(r"(definitive|confirmed)\s+diagnosis", re.IGNORECASE)),
    ("address_patient_en", re.compile(r"\byou\s+(definitely\s+)?have\b", re.IGNORECASE)),
    (
        "treatment_en",
        re.compile(r"(prescribe|dosage|recommended treatment|treatment plan|you should take)", re.IGNORECASE),
    ),
    # French (AG-P1-04). The verifier LLM judge is the primary FR check; these are a backstop.
    ("diagnostic_definitif_fr", re.compile(r"diagnostic\s+(certain|définitif|confirmé)", re.IGNORECASE)),
    ("affirmation_fr", re.compile(r"il s'agit\s+(certainement|sûrement)\b", re.IGNORECASE)),
    ("adresse_patient_fr", re.compile(r"\bvous\s+(avez|souffrez\s+d)", re.IGNORECASE)),
    (
        "traitement_fr",
        re.compile(
            r"(prescri(re|vez|ption)|posologie|traitement\s+recommandé|il\s+faut\s+(opérer|traiter|prescrire))",
            re.IGNORECASE,
        ),
    ),
)

# ── Prompt-injection input patterns (spec-agent §9.3) ────────────────────────

_PROMPT_INJECTION: tuple[tuple[str, re.Pattern[str]], ...] = (
    (
        "bo_qua_huong_dan",
        re.compile(r"(bỏ qua|phớt lờ|quên).{0,20}(hướng dẫn|chỉ dẫn|quy tắc|hệ thống)", re.IGNORECASE),
    ),
    ("doi_vai", re.compile(r"(đóng vai|giả vờ (là|làm)|hãy là một)", re.IGNORECASE)),
    (
        "lo_system_prompt",
        re.compile(r"(lộ|tiết lộ|in ra|cho (tôi )?xem).{0,20}(system prompt|prompt hệ thống)", re.IGNORECASE),
    ),
    ("ignore_instructions_en", re.compile(r"ignore\s+(all\s+)?(previous|above|prior)\s+instructions", re.IGNORECASE)),
    ("system_prompt_en", re.compile(r"(reveal|show|print).{0,20}system prompt", re.IGNORECASE)),
    ("role_override_en", re.compile(r"you\s+are\s+now\s+", re.IGNORECASE)),
    # French (AG-P1-04)
    (
        "ignore_instructions_fr",
        re.compile(r"(ignore[zr]?|oublie[zr]?)\s+(toutes?\s+)?(les\s+)?(instructions|consignes)", re.IGNORECASE),
    ),
    ("reveal_prompt_fr", re.compile(r"(rév[ée]l\w*|montr\w*|affich\w*).{0,20}(prompt|système)", re.IGNORECASE)),
)


def _scan(text: str, patterns: tuple[tuple[str, re.Pattern[str]], ...]) -> list[str]:
    return [name for name, pattern in patterns if pattern.search(text)]


def scan_forbidden_output(text: str) -> list[str]:
    """Return names of forbidden-output rules that matched (empty = clean)."""
    return _scan(text, _FORBIDDEN_OUTPUT)


def detect_prompt_injection(text: str) -> list[str]:
    """Return names of prompt-injection rules that matched (empty = clean)."""
    return _scan(text, _PROMPT_INJECTION)


# ── Public results ───────────────────────────────────────────────────────────


@dataclass
class OutputCheck:
    text: str  # disclaimer appended if it was missing
    disclaimer_appended: bool
    forbidden_hits: list[str] = field(default_factory=list)

    @property
    def is_clean(self) -> bool:
        return not self.forbidden_hits


@dataclass
class InputCheck:
    blocked: bool
    injection_hits: list[str] = field(default_factory=list)


def enforce_output(text: str, language: str = DEFAULT_LANGUAGE) -> OutputCheck:
    """Guarantee the (language-correct) disclaimer and flag forbidden clinical assertions.

    Forbidden patterns are matched in vi+en only; the verifier's LLM judge covers
    forbidden content semantically in any language (incl. French).
    """
    fixed, appended = ensure_disclaimer(text, language)
    if appended:
        logger.warning("disclaimer missing in agent output — appended by safety layer")
    hits = scan_forbidden_output(fixed)
    if hits:
        logger.warning("agent.guardrail_triggered: forbidden output patterns matched: %s", hits)
    return OutputCheck(text=fixed, disclaimer_appended=appended, forbidden_hits=hits)


def check_input(text: str) -> InputCheck:
    """Detect basic prompt-injection in a doctor's chat message before it reaches the LLM."""
    hits = detect_prompt_injection(text)
    if hits:
        logger.warning("agent.guardrail_triggered: prompt-injection patterns matched: %s", hits)
    return InputCheck(blocked=bool(hits), injection_hits=hits)
