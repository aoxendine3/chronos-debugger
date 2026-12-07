#!/usr/bin/env python3
"""
Chronos Swarm Debugger v2.0.0 — Extended Thinking & Reasoning Exporter
----------------------------------------------------------------------
Records extended thinking blocks, tool decisions, and state transitions into
deterministic Chronos v2 JSONL files without mutating working directory.
"""

from __future__ import annotations

import argparse
import pathlib
import sys
from typing import Any, Callable, Dict, Optional, Union

SCRIPT_DIR = pathlib.Path(__file__).resolve().parent
if str(SCRIPT_DIR.parent) not in sys.path:
    sys.path.insert(0, str(SCRIPT_DIR.parent))

from integrations.chronos_sdk import ChronosTracer  # noqa: E402


class ChronosClaudeThinkingExporter:
    def __init__(
        self,
        log_path: Union[str, pathlib.Path] = "chronos_claude_thinking.jsonl",
        *,
        run_id: str = "thinking-run-001",
        mode: str = "w",
        batch_size: int = 1,
        sanitize: bool = False,
        clock: Optional[Callable[[], str]] = None,
    ) -> None:
        self.tracer = ChronosTracer(
            log_path,
            run_id=run_id,
            mode=mode,
            batch_size=batch_size,
            sanitize=sanitize,
            clock=clock,
        )
        self.log_path = self.tracer.log_path

    @property
    def step_index(self) -> int:
        return self.tracer.step_index

    def record_thinking_step(
        self,
        role: str,
        prompt: str,
        thinking_content: str,
        final_response: str,
        *,
        state: Optional[Dict[str, Any]] = None,
        step_id: Optional[str] = None,
        parent_id: Optional[str] = None,
        status: str = "ok",
        timestamp: Optional[str] = None,
        duration_ms: Optional[float] = None,
    ) -> Dict[str, Any]:
        """Record an extended-thinking reasoning turn."""
        snap = state if state is not None else {
            "turn": self.step_index + 1,
            "role": role,
            "thinking_chars": len(thinking_content or ""),
            "response_chars": len(final_response or ""),
        }
        return self.tracer.record_step(
            role=f"Reasoning::{role}",
            step_type="EXTENDED_THINKING_STEP",
            source="MODEL",
            thinking=thinking_content,
            content={
                "prompt": prompt,
                "response": final_response,
            },
            state=snap,
            status=status,
            step_id=step_id,
            parent_id=parent_id,
            timestamp=timestamp,
            duration_ms=duration_ms,
        )

    def flush(self) -> int:
        return self.tracer.flush()

    def close(self) -> None:
        self.tracer.close()

    def __enter__(self) -> "ChronosClaudeThinkingExporter":
        return self

    def __exit__(self, exc_type: Any, exc: Any, tb: Any) -> None:
        self.flush()


def build_demo_trace(output_path: Union[str, pathlib.Path]) -> pathlib.Path:
    out = pathlib.Path(output_path)
    with ChronosClaudeThinkingExporter(out, run_id="reasoning-ringbuf-001", mode="w") as exp:
        exp.record_thinking_step(
            role="SystemsArchitect",
            prompt="Design a lock-free virtualized timeline for 10,000+ JSONL trace steps in a single HTML file.",
            thinking_content=(
                "1. Rendering 10,000 DOM nodes stalls layout & reflow.\n"
                "2. Use fixed 64px row stride with viewport slice [startIdx, endIdx] + 6-row overscan.\n"
                "3. Precompute lowercase search index per step once at parse time for O(1) substring scan.\n"
                "4. Compute structural state diffs lazily on step selection."
            ),
            final_response="Implemented virtualized scroll viewport (<30 live DOM nodes at 10,000 steps) with pre-indexed full-payload search and structural state diffing.",
            state={"dom_strategy": "full_list", "max_tested_steps": 200, "csp_locked": False},
            step_id="think-0",
            parent_id=None,
            timestamp="2026-10-09T19:08:00Z",
            duration_ms=420.8,
        )
        exp.record_thinking_step(
            role="VerificationEngineer",
            prompt="Harden privacy and share-link behavior for sensitive production traces.",
            thinking_content=(
                "1. Enforce connect-src 'none' via Content-Security-Policy meta tag.\n"
                "2. Never write trace payloads into location.hash without explicit user consent.\n"
                "3. Run automatic secret redaction before generating share links or exporting sanitized JSONL."
            ),
            final_response="Added strict CSP meta policy, informed-consent share dialog with default secret redaction, and one-click sanitized JSONL export.",
            state={"dom_strategy": "virtualized_window", "max_tested_steps": 10000, "csp_locked": True},
            step_id="think-1",
            parent_id="think-0",
            timestamp="2026-10-09T19:08:03Z",
            duration_ms=305.1,
        )
    return out


def main(argv: Optional[list[str]] = None) -> int:
    parser = argparse.ArgumentParser(description="Generate deterministic Extended Thinking Chronos JSONL trace.")
    parser.add_argument(
        "--output",
        "-o",
        default="sample_claude_thinking.jsonl",
        help="Destination JSONL file path (default: ./sample_claude_thinking.jsonl)",
    )
    args = parser.parse_args(argv)
    out = build_demo_trace(args.output)
    print(f"Exported deterministic Extended Thinking trace (2 steps) to {out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
