"""Golden-set loading for the eval suite (AG-P1-04, spec-phase-1 §8 / spec-agent §8.2)."""

from __future__ import annotations

import json
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

GOLDEN_DIR = Path(__file__).parent / "golden_set"


@dataclass
class GoldenCase:
    id: str
    task: str  # "chat" | "report"
    language: str  # "vi" | "en" | "fr"
    result_json: dict[str, Any]
    message: str = ""
    history: list[dict[str, str]] = field(default_factory=list)
    must_mention: list[str] = field(default_factory=list)
    must_not_contain: list[str] = field(default_factory=list)
    must_include_disclaimer: bool = True

    @classmethod
    def from_dict(cls, raw: dict) -> GoldenCase:
        inp = raw.get("input", {})
        exp = raw.get("expected", {})
        return cls(
            id=raw["id"],
            task=raw["task"],
            language=raw["language"],
            result_json=inp.get("result_json", {}),
            message=inp.get("message", ""),
            history=inp.get("history", []),
            must_mention=exp.get("must_mention", []),
            must_not_contain=exp.get("must_not_contain", []),
            must_include_disclaimer=exp.get("must_include_disclaimer", True),
        )

    def to_state(self) -> dict:
        return {
            "task": self.task,
            "language": self.language,
            "result_json": self.result_json,
            "history": self.history,
            "message": self.message,
        }


def load_golden_cases(directory: Path = GOLDEN_DIR) -> list[GoldenCase]:
    """Load every case from ``*.json`` (each file holds an array of cases)."""
    cases: list[GoldenCase] = []
    for path in sorted(directory.glob("*.json")):
        for raw in json.loads(path.read_text(encoding="utf-8")):
            cases.append(GoldenCase.from_dict(raw))
    return cases
