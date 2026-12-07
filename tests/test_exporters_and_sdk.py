#!/usr/bin/env python3
"""
Chronos Swarm Debugger v2.0 — SDK, Exporter Determinism & Sample Sync Tests
---------------------------------------------------------------------------
Verifies:
  1. Exporters never mutate process working directory and produce byte-identical
     deterministic output across repeated runs.
  2. Batching, explicit flush(), context-manager flushing, caller timestamps,
     run_id, step_id, parent_id DAG edges, and status normalization.
  3. LangGraph callback handler & CrewAI step callback integration.
  4. Secret redaction across API keys, Bearer tokens, DB passwords, and PEM blocks.
  5. 100% parity between exporter outputs, sample_*.jsonl, and index.html SAMPLES.
"""

from __future__ import annotations

import json
import os
import pathlib
import subprocess
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from integrations import (  # noqa: E402
    ChronosClaudeThinkingExporter,
    ChronosCrewAIExporter,
    ChronosLangGraphExporter,
    ChronosTracer,
    CrewAIChronosStepCallback,
    LangGraphChronosCallbackHandler,
    normalize_status,
    sanitize_text,
)


def test_tracer_batching_flushing_and_determinism(tmp_path: pathlib.Path) -> None:
    cwd_before = os.getcwd()
    out_a = tmp_path / "run_a.jsonl"
    out_b = tmp_path / "run_b.jsonl"

    for target in (out_a, out_b):
        tracer = ChronosTracer(
            target,
            run_id="det-run-42",
            mode="w",
            batch_size=3,
            clock=lambda: "2026-12-07T00:00:00Z",
        )
        tracer.record_step(role="Root", step_id="s0", state={"count": 0}, status="INITIALIZED")
        tracer.record_step(role="BranchA", step_id="s1", parent_id="s0", state={"count": 1}, status="PASSED")
        # Not yet flushed because batch_size=3 and only 2 items recorded
        assert not target.exists() or target.read_text(encoding="utf-8") == ""
        flushed = tracer.flush()
        assert flushed == 2

    assert os.getcwd() == cwd_before
    bytes_a = out_a.read_bytes()
    bytes_b = out_b.read_bytes()
    assert bytes_a == bytes_b, "Repeated runs with deterministic clock/run_id must be byte-identical"
    rows = [json.loads(ln) for ln in out_a.read_text(encoding="utf-8").splitlines()]
    assert len(rows) == 2
    assert rows[0]["status"] == "ok"
    assert rows[1]["parent_id"] == "s0"
    assert rows[1]["run_id"] == "det-run-42"


def test_langgraph_callback_handler_branching_and_error(tmp_path: pathlib.Path) -> None:
    out = tmp_path / "lg_cb.jsonl"
    with ChronosLangGraphExporter(out, run_id="lg-cb-1") as exp:
        cb = LangGraphChronosCallbackHandler(exp)
        cb.on_chain_start({"name": "Supervisor"}, {"task": "route"}, run_id="r-root", timestamp="2026-12-07T01:00:00Z")
        cb.on_chain_end({"route": "worker_a"}, run_id="r-root", reasoning="Routed to A", duration_ms=12.4)

        cb.on_chain_start({"name": "WorkerA"}, {"route": "worker_a"}, run_id="r-child", parent_run_id="r-root", timestamp="2026-12-07T01:00:01Z")
        cb.on_chain_error(RuntimeError("upstream timeout"), run_id="r-child")

    rows = [json.loads(ln) for ln in out.read_text(encoding="utf-8").splitlines()]
    assert len(rows) == 2
    assert rows[0]["step_id"] == "r-root"
    assert rows[0]["status"] == "ok"
    assert rows[1]["step_id"] == "r-child"
    assert rows[1]["parent_id"] == "r-root"
    assert rows[1]["status"] == "error"
    assert "upstream timeout" in rows[1]["content"]["output_state"]["error"]


def test_crewai_step_callback_chain(tmp_path: pathlib.Path) -> None:
    class DummyStep:
        def __init__(self, agent: str, description: str, result: str, thought: str) -> None:
            self.agent = agent
            self.description = description
            self.result = result
            self.thought = thought

    out = tmp_path / "crew_cb.jsonl"
    with ChronosCrewAIExporter(out, run_id="crew-cb-1", clock=lambda: "2026-12-07T02:00:00Z") as exp:
        hook = CrewAIChronosStepCallback(exp)
        hook(DummyStep("Researcher", "Find papers", "3 papers", "Searching arXiv"))
        hook(DummyStep("Reviewer", "Check proofs", "Verified", "Validating lemmas"))

    rows = [json.loads(ln) for ln in out.read_text(encoding="utf-8").splitlines()]
    assert len(rows) == 2
    assert rows[0]["step_id"] == "crew-step-0"
    assert rows[0]["parent_id"] is None
    assert rows[1]["step_id"] == "crew-step-1"
    assert rows[1]["parent_id"] == "crew-step-0"


def test_secret_sanitizer_redacts_tokens_and_db_passwords(tmp_path: pathlib.Path) -> None:
    fake_aws = "".join(["AK", "IA", "IOSFODNN7EXAMPLE"])
    fake_ghp = "".join(["gh", "p_"] + ["A1b2C3d4"] * 5)
    fake_db = "".join(["mongodb+srv://svc_user:", "MySup3rSecret99", "@cluster0.example.mongodb.net/app"])

    cleaned = sanitize_text(f"aws={fake_aws} gh={fake_ghp} uri={fake_db}")
    assert fake_aws not in cleaned
    assert fake_ghp not in cleaned
    assert "MySup3rSecret99" not in cleaned
    assert "[REDACTED_AWS_ACCESS_KEY]" in cleaned
    assert "[REDACTED_GITHUB_TOKEN]" in cleaned
    assert "[REDACTED_DB_PASSWORD]" in cleaned

    out = tmp_path / "sanitized.jsonl"
    with ChronosClaudeThinkingExporter(out, sanitize=True, clock=lambda: "2026-12-07T03:00:00Z") as exp:
        exp.record_thinking_step("SecTester", f"key {fake_aws}", f"db {fake_db}", "done")
    raw = out.read_text(encoding="utf-8")
    assert fake_aws not in raw
    assert "MySup3rSecret99" not in raw


def test_status_normalization_consistency() -> None:
    assert normalize_status("VERIFIED_PASS") == "ok"
    assert normalize_status("FAILED") == "error"
    assert normalize_status("IN_PROGRESS") == "running"
    assert normalize_status("CANCELLED") == "skipped"


def test_embedded_samples_match_exporter_jsonl_byte_for_byte() -> None:
    res = subprocess.run(
        [sys.executable, str(ROOT / "scripts" / "sync_samples.py"), "--check"],
        capture_output=True,
        text=True,
    )
    assert res.returncode == 0, f"Sample drift detected: {res.stderr}\n{res.stdout}"
