#!/usr/bin/env python3
"""
Chronos Swarm Debugger v2.0.0 — LangGraph State-Transition & Callback Exporter
------------------------------------------------------------------------------
Supports:
  - Direct programmatic node & branch logging (`ChronosLangGraphExporter`)
  - LangChain / LangGraph callback handler interface (`LangGraphChronosCallbackHandler`)
  - Parent/child branching DAG lineage (`step_id`, `parent_id`), caller timestamps,
    world-state snapshots for before/after time-travel diffing, batching, and flushing.
  - Deterministic CLI sample generation with zero process cwd mutation.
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


class ChronosLangGraphExporter:
    def __init__(
        self,
        log_path: Union[str, pathlib.Path] = "chronos_langgraph_run.jsonl",
        *,
        run_id: str = "langgraph-run-001",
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

    def record_node_execution(
        self,
        node_name: str,
        input_state: Dict[str, Any],
        output_state: Dict[str, Any],
        reasoning: str = "",
        *,
        step_id: Optional[str] = None,
        parent_id: Optional[str] = None,
        status: str = "ok",
        timestamp: Optional[str] = None,
        duration_ms: Optional[float] = None,
        tool_calls: Optional[list] = None,
    ) -> Dict[str, Any]:
        """Record a LangGraph node state transition with full DAG and state-diff metadata."""
        merged_state = {**input_state, **output_state}
        payload: Dict[str, Any] = {
            "input_state": input_state,
            "output_state": output_state,
        }
        if tool_calls:
            payload["tool_calls"] = tool_calls

        return self.tracer.record_step(
            role=f"LangGraph::{node_name}",
            step_type="LANGGRAPH_NODE_STEP",
            source="MODEL",
            thinking=reasoning,
            content=payload,
            state=merged_state,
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

    def __enter__(self) -> "ChronosLangGraphExporter":
        return self

    def __exit__(self, exc_type: Any, exc: Any, tb: Any) -> None:
        self.flush()


class LangGraphChronosCallbackHandler:
    """Drop-in callback handler compatible with LangChain / LangGraph run_id & parent_run_id hooks."""

    def __init__(self, exporter: ChronosLangGraphExporter) -> None:
        self.exporter = exporter
        self._pending: Dict[str, Dict[str, Any]] = {}

    def on_chain_start(
        self,
        serialized: Dict[str, Any],
        inputs: Dict[str, Any],
        *,
        run_id: Any,
        parent_run_id: Any = None,
        timestamp: Optional[str] = None,
        **kwargs: Any,
    ) -> None:
        rid = str(run_id)
        name = (serialized or {}).get("name") or kwargs.get("name") or "GraphNode"
        self._pending[rid] = {
            "node_name": name,
            "inputs": dict(inputs) if isinstance(inputs, dict) else {"input": inputs},
            "parent_id": str(parent_run_id) if parent_run_id else None,
            "timestamp": timestamp,
        }

    def on_chain_end(
        self,
        outputs: Dict[str, Any],
        *,
        run_id: Any,
        reasoning: str = "",
        timestamp: Optional[str] = None,
        duration_ms: Optional[float] = None,
        **kwargs: Any,
    ) -> Dict[str, Any]:
        rid = str(run_id)
        start = self._pending.pop(rid, {"node_name": "GraphNode", "inputs": {}, "parent_id": None, "timestamp": None})
        out_dict = dict(outputs) if isinstance(outputs, dict) else {"output": outputs}
        return self.exporter.record_node_execution(
            node_name=start["node_name"],
            input_state=start["inputs"],
            output_state=out_dict,
            reasoning=reasoning,
            step_id=rid,
            parent_id=start["parent_id"],
            status="ok",
            timestamp=timestamp or start["timestamp"],
            duration_ms=duration_ms,
        )

    def on_chain_error(
        self,
        error: Union[Exception, str],
        *,
        run_id: Any,
        timestamp: Optional[str] = None,
        **kwargs: Any,
    ) -> Dict[str, Any]:
        rid = str(run_id)
        start = self._pending.pop(rid, {"node_name": "GraphNode", "inputs": {}, "parent_id": None, "timestamp": None})
        return self.exporter.record_node_execution(
            node_name=start["node_name"],
            input_state=start["inputs"],
            output_state={"error": str(error)},
            reasoning="Node execution raised an exception.",
            step_id=rid,
            parent_id=start["parent_id"],
            status="error",
            timestamp=timestamp or start["timestamp"],
        )


def build_demo_trace(output_path: Union[str, pathlib.Path]) -> pathlib.Path:
    """Write deterministic branching LangGraph sample trace (fork, retry error, and join)."""
    out = pathlib.Path(output_path)
    with ChronosLangGraphExporter(out, run_id="lg-q3-market-001", mode="w") as exp:
        exp.record_node_execution(
            node_name="PlannerAgent",
            input_state={"query": "Synthesize Q3 enterprise AI infrastructure trends", "confidence": 0.0},
            output_state={
                "plan": ["fetch_sec_filings", "benchmark_latency_claims", "audit_financials"],
                "branches_active": 2,
                "confidence": 0.35,
            },
            reasoning="User requested verified Q3 market analysis. Forking execution into two parallel worker branches: SEC filing retrieval and benchmark latency validation.",
            step_id="lg-plan-0",
            parent_id=None,
            timestamp="2026-10-09T19:00:00Z",
            duration_ms=142.5,
        )
        exp.record_node_execution(
            node_name="SecFilingWorker",
            input_state={"query": "Synthesize Q3 enterprise AI infrastructure trends", "branch": "sec_filings", "filings_retrieved": 0},
            output_state={"filings_retrieved": 10, "filing_bytes": 482011, "confidence": 0.62},
            reasoning="Branch A: Retrieved 10 Form 10-Q filings and extracted capex & gross-margin tables.",
            step_id="lg-branch-sec-1",
            parent_id="lg-plan-0",
            timestamp="2026-10-09T19:00:02Z",
            duration_ms=618.2,
            tool_calls=[{"tool": "sec_edgar_fetch", "ticker_count": 10, "status": "ok"}],
        )
        exp.record_node_execution(
            node_name="BenchmarkScraperWorker",
            input_state={"query": "Synthesize Q3 enterprise AI infrastructure trends", "branch": "benchmarks", "retries": 0},
            output_state={"error": "HTTP 429 rate limit on vendor leaderboard endpoint", "retries": 1},
            reasoning="Branch B attempt 1 hit upstream HTTP 429 rate limit; scheduling exponential backoff retry.",
            step_id="lg-branch-bench-err-2",
            parent_id="lg-plan-0",
            status="error",
            timestamp="2026-10-09T19:00:02Z",
            duration_ms=210.0,
        )
        exp.record_node_execution(
            node_name="BenchmarkScraperWorker",
            input_state={"branch": "benchmarks", "retries": 1},
            output_state={"benchmarks_verified": 14, "p99_improvement_x": 6.4, "retries": 1, "confidence": 0.84},
            reasoning="Branch B retry succeeded using cached mirror; validated 14 latency benchmarks.",
            step_id="lg-branch-bench-ok-3",
            parent_id="lg-branch-bench-err-2",
            status="ok",
            timestamp="2026-10-09T19:00:04Z",
            duration_ms=389.7,
        )
        exp.record_node_execution(
            node_name="FinancialAuditor",
            input_state={"filings_retrieved": 10, "benchmarks_verified": 14, "branches_active": 2, "confidence": 0.84},
            output_state={
                "branches_active": 0,
                "audit_status": "VERIFIED_PASS",
                "confidence": 0.994,
                "merged_parents": ["lg-branch-sec-1", "lg-branch-bench-ok-3"],
            },
            reasoning="Joined both worker branches, cross-checked capex totals against 10-Q footnotes, and sealed final synthesis.",
            step_id="lg-join-audit-4",
            parent_id="lg-branch-sec-1",
            status="ok",
            timestamp="2026-10-09T19:00:06Z",
            duration_ms=195.4,
        )
    return out


def main(argv: Optional[list[str]] = None) -> int:
    parser = argparse.ArgumentParser(description="Generate deterministic LangGraph Chronos JSONL trace.")
    parser.add_argument(
        "--output",
        "-o",
        default="sample_langgraph_chronos.jsonl",
        help="Destination JSONL file path (default: ./sample_langgraph_chronos.jsonl)",
    )
    args = parser.parse_args(argv)
    out = build_demo_trace(args.output)
    print(f"Exported deterministic LangGraph trace (5 steps) to {out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
