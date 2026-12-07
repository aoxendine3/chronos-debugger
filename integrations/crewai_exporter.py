#!/usr/bin/env python3
"""
Chronos Swarm Debugger v2.0.0 — CrewAI Multi-Agent Task & Step Callback Exporter
--------------------------------------------------------------------------------
Supports programmatic logging (`ChronosCrewAIExporter`), CrewAI `step_callback` /
`task_callback` hooks (`CrewAIChronosStepCallback`), deterministic timestamps,
parent/child handoff lineage, state snapshots, batching, and zero cwd mutation.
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


class ChronosCrewAIExporter:
    def __init__(
        self,
        log_path: Union[str, pathlib.Path] = "chronos_crewai_run.jsonl",
        *,
        run_id: str = "crewai-run-001",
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

    def record_task_step(
        self,
        agent_role: str,
        task_description: str,
        task_output: str,
        internal_thoughts: str = "",
        *,
        state: Optional[Dict[str, Any]] = None,
        step_id: Optional[str] = None,
        parent_id: Optional[str] = None,
        status: str = "ok",
        timestamp: Optional[str] = None,
        duration_ms: Optional[float] = None,
    ) -> Dict[str, Any]:
        """Record a CrewAI agent task execution step."""
        snap = state if state is not None else {
            "active_agent": agent_role,
            "last_task": task_description,
            "completed_steps": self.step_index + 1,
        }
        return self.tracer.record_step(
            role=f"CrewAI::{agent_role}",
            step_type="CREWAI_TASK_STEP",
            source="MODEL",
            thinking=internal_thoughts,
            content={
                "task": task_description,
                "result": task_output,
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

    def __enter__(self) -> "ChronosCrewAIExporter":
        return self

    def __exit__(self, exc_type: Any, exc: Any, tb: Any) -> None:
        self.flush()


class CrewAIChronosStepCallback:
    """Callable adapter for CrewAI `Crew(step_callback=..., task_callback=...)`."""

    def __init__(self, exporter: ChronosCrewAIExporter, default_role: str = "CrewAgent") -> None:
        self.exporter = exporter
        self.default_role = default_role
        self._last_step_id: Optional[str] = None

    def __call__(self, step_output: Any) -> Dict[str, Any]:
        role = getattr(step_output, "agent", None) or getattr(step_output, "role", None) or self.default_role
        thought = getattr(step_output, "thought", None) or getattr(step_output, "log", "") or ""
        task_desc = getattr(step_output, "description", None) or getattr(step_output, "tool", "agent_step")
        result = getattr(step_output, "result", None) or getattr(step_output, "raw", None) or str(step_output)
        sid = f"crew-step-{self.exporter.step_index}"
        rec = self.exporter.record_task_step(
            agent_role=str(role),
            task_description=str(task_desc),
            task_output=str(result),
            internal_thoughts=str(thought),
            step_id=sid,
            parent_id=self._last_step_id,
        )
        self._last_step_id = sid
        return rec


def build_demo_trace(output_path: Union[str, pathlib.Path]) -> pathlib.Path:
    out = pathlib.Path(output_path)
    with ChronosCrewAIExporter(out, run_id="crew-observability-001", mode="w") as exp:
        exp.record_task_step(
            agent_role="Lead Systems Researcher",
            task_description="Audit failure modes in multi-agent JSONL trace tooling",
            task_output="Cataloged 4 primary gaps: missing state diffs, flat non-DAG lists, silent parse drops, and unredacted share URLs.",
            internal_thoughts="Reviewed 15 incident postmortems across distributed agent teams.",
            state={"phase": "discovery", "risks_identified": 4, "mitigations_verified": 0, "release_ready": False},
            step_id="crew-0",
            parent_id=None,
            timestamp="2026-10-09T19:05:00Z",
            duration_ms=312.0,
        )
        exp.record_task_step(
            agent_role="Security & Privacy Engineer",
            task_description="Verify client-side secret redaction and CSP air-gap isolation",
            task_output="Enforced connect-src 'none' CSP and verified automatic token scrubbing before export or link sharing.",
            internal_thoughts="Tested redaction patterns against AWS, Stripe, GitHub PAT, Bearer, and DB connection strings.",
            state={"phase": "hardening", "risks_identified": 4, "mitigations_verified": 4, "release_ready": True},
            step_id="crew-1",
            parent_id="crew-0",
            timestamp="2026-10-09T19:05:04Z",
            duration_ms=278.4,
        )
    return out


def main(argv: Optional[list[str]] = None) -> int:
    parser = argparse.ArgumentParser(description="Generate deterministic CrewAI Chronos JSONL trace.")
    parser.add_argument(
        "--output",
        "-o",
        default="sample_crewai_chronos.jsonl",
        help="Destination JSONL file path (default: ./sample_crewai_chronos.jsonl)",
    )
    args = parser.parse_args(argv)
    out = build_demo_trace(args.output)
    print(f"Exported deterministic CrewAI trace (2 steps) to {out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
