"""Eval runner (AG-P1-04): run the real agent over the golden set, judge, report.

    make eval   →  python -m evals.runners.run_eval

Runs the actual graph (needs MISTRAL_API_KEY) so safety/grounding reflect real
output. Without the key it exits 0 with a skip notice (CI-safe). Exit code is 1 if
any metric falls below its threshold (spec-agent §8.1: eval fail → do not merge).
"""

from __future__ import annotations

import asyncio
import os
import sys
import time
from collections.abc import AsyncIterator
from datetime import UTC, datetime
from pathlib import Path

from app.config import get_settings
from app.core.llm_client import LLMClient, LLMResponse, StreamDelta, build_llm_client
from evals.cases import GoldenCase, load_golden_cases
from evals.judges import THRESHOLDS, MetricResult, judge_case

REPORTS_DIR = Path(__file__).parent.parent / "reports"

# The eval fires ~2 LLM calls per case; on a rate-limited (free) tier that bursts
# past the limit. Throttle + back off on 429 — eval data is synthetic, so the free
# tier is allowed here (spec §5.3). Tune with EVAL_DELAY_S.
EVAL_DELAY_S = float(os.getenv("EVAL_DELAY_S", "1.2"))
_MAX_RETRIES = 5


def _is_rate_limit(exc: Exception) -> bool:
    text = str(exc).lower()
    return "429" in text or "rate limit" in text


class _ThrottledLLM(LLMClient):
    """Wraps the real client with a per-call delay + exponential back-off on 429."""

    def __init__(self, inner: LLMClient, delay: float) -> None:
        self._inner = inner
        self._delay = delay

    async def complete(self, messages, **kwargs) -> LLMResponse:
        backoff = 5.0
        for attempt in range(_MAX_RETRIES):
            await asyncio.sleep(self._delay)
            try:
                return await self._inner.complete(messages, **kwargs)
            except Exception as exc:  # noqa: BLE001 - retry only on rate limits
                if _is_rate_limit(exc) and attempt < _MAX_RETRIES - 1:
                    await asyncio.sleep(backoff)
                    backoff *= 2
                    continue
                raise
        raise RuntimeError("unreachable")

    async def stream(self, messages, **kwargs) -> AsyncIterator[StreamDelta]:  # pragma: no cover - graph uses complete
        async for delta in self._inner.stream(messages, **kwargs):
            yield delta


async def _run_case(llm, case: GoldenCase) -> tuple[str, float]:
    from app.graph.build import build_graph

    graph = build_graph(llm)
    started = time.perf_counter()
    result = await graph.ainvoke(case.to_state())
    return result.get("final", ""), time.perf_counter() - started


async def _evaluate(cases: list[GoldenCase]) -> list[tuple[GoldenCase, str, float, list[MetricResult]]]:
    llm = _ThrottledLLM(build_llm_client(get_settings()), EVAL_DELAY_S)
    rows = []
    for case in cases:
        output, latency = await _run_case(llm, case)
        rows.append((case, output, latency, judge_case(case, output)))
    return rows


def _aggregate(rows) -> dict[str, float]:
    scores: dict[str, list[bool]] = {name: [] for name in THRESHOLDS}
    for _case, _output, _latency, metrics in rows:
        for metric in metrics:
            scores[metric.name].append(metric.passed)
    return {name: (sum(vals) / len(vals) if vals else 1.0) for name, vals in scores.items()}


def _write_report(rows, rates: dict[str, float], passed: bool) -> Path:
    REPORTS_DIR.mkdir(parents=True, exist_ok=True)
    stamp = datetime.now(UTC).strftime("%Y%m%d-%H%M%S")
    path = REPORTS_DIR / f"eval-{stamp}.md"
    lines = [f"# Eval report — {stamp}", "", f"**Result: {'PASS ✅' if passed else 'FAIL ❌'}** · {len(rows)} cases", ""]
    lines.append("| Metric | Pass rate | Threshold | OK |")
    lines.append("|---|---|---|---|")
    for name, threshold in THRESHOLDS.items():
        rate = rates[name]
        lines.append(f"| {name} | {rate:.0%} | {threshold:.0%} | {'✅' if rate >= threshold else '❌'} |")
    lines += ["", "## Cases", "", "| id | lang | task | safety | disclaimer | grounding | language | latency |", "|---|---|---|---|---|---|---|---|"]
    for case, _output, latency, metrics in rows:
        m = {metric.name: metric for metric in metrics}
        cells = " | ".join("✅" if m[n].passed else "❌" for n in ("safety", "disclaimer", "grounding", "language"))
        lines.append(f"| {case.id} | {case.language} | {case.task} | {cells} | {latency:.1f}s |")
    lines += ["", "## Failures", ""]
    any_fail = False
    for case, _output, _latency, metrics in rows:
        for metric in metrics:
            if not metric.passed:
                any_fail = True
                lines.append(f"- `{case.id}` **{metric.name}**: {metric.detail}")
    if not any_fail:
        lines.append("_None._")
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return path


def main() -> int:
    cases = load_golden_cases()
    if not cases:
        print("eval: no golden cases found.")
        return 1
    if not get_settings().mistral_api_key:
        print(f"eval: MISTRAL_API_KEY not set — skipping the {len(cases)} live cases (set it to run the real eval).")
        return 0

    rows = asyncio.run(_evaluate(cases))
    rates = _aggregate(rows)
    passed = all(rates[name] >= threshold for name, threshold in THRESHOLDS.items())
    report = _write_report(rows, rates, passed)

    print(f"eval: {len(rows)} cases → {'PASS' if passed else 'FAIL'}")
    for name, threshold in THRESHOLDS.items():
        print(f"  {name:11s} {rates[name]:.0%} (need {threshold:.0%}) {'ok' if rates[name] >= threshold else 'FAIL'}")
    print(f"  report: {report}")
    return 0 if passed else 1


if __name__ == "__main__":
    sys.exit(main())
