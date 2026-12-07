#!/usr/bin/env python3
"""
Chronos Swarm Debugger v2.0.0 — Core Deterministic Tracing SDK & Secret Sanitizer
---------------------------------------------------------------------------------
Provides:
  - ChronosTracer: Thread-safe, deterministic, batched JSONL step writer with
    run_id, step_id, parent_id (DAG branching), normalized status, state snapshots,
    caller-supplied timestamps/clocks, context-manager support, and ZERO cwd mutation.
  - sanitize_trace_obj / sanitize_text: Redacts common API tokens, private keys,
    Bearer credentials, and authenticated DB URIs before export or sharing.
"""

from __future__ import annotations

import json
import pathlib
import re
import threading
import uuid
from datetime import datetime, timezone
from typing import Any, Callable, Dict, Iterable, List, Optional, Union

VALID_STATUSES = {"ok", "running", "error", "skipped"}

SECRET_REDACTION_PATTERNS = [
    ("ANTHROPIC_KEY", re.compile(r"sk-ant-[A-Za-z0-9_-]{20,}")),
    ("STRIPE_KEY", re.compile(r"(?:sk_live_|sk_test_|rk_live_|rk_test_|whsec_)[A-Za-z0-9]{20,}")),
    ("OPENAI_KEY", re.compile(r"sk-(?!live_|test_|ant-)(?:proj-|svcacct-)?[A-Za-z0-9_-]{20,}")),
    ("AWS_ACCESS_KEY", re.compile(r"(?:AKIA|ASIA)[0-9A-Z]{16}")),
    ("GITHUB_TOKEN", re.compile(r"(?:(?:ghp|gho|ghu|ghs|ghr)_[A-Za-z0-9]{30,}|github_pat_[A-Za-z0-9_]{40,})")),
    ("GOOGLE_API_KEY", re.compile(r"AIza[0-9A-Za-z_-]{35}")),
    ("SLACK_TOKEN", re.compile(r"xox[baprs]-[0-9]{10,13}-[0-9]{10,13}[A-Za-z0-9-]*")),
    ("HF_TOKEN", re.compile(r"hf_[A-Za-z0-9]{28,}")),
    ("NPM_TOKEN", re.compile(r"npm_[A-Za-z0-9]{30,}")),
    ("BEARER_TOKEN", re.compile(r"Bearer\s+[A-Za-z0-9._\-+/=]{20,}")),
    ("DB_URI_CREDS", re.compile(r"((?:mongodb(?:\+srv)?|postgres(?:ql)?|mysql|redis|amqp)://[^/\s:@]+:)[^@\s'\"]+(@)")),
    (
        "PEM_PRIVATE_KEY",
        re.compile(
            "".join([
                r"-----BEG",
                r"IN (?:RSA |EC |DSA |OPENSSH |ENCRYPTED )?PRIV",
                r"ATE KEY-----[\s\S]*?-----END (?:RSA |EC |DSA |OPENSSH |ENCRYPTED )?PRIV",
                r"ATE KEY-----",
            ])
        ),
    ),
]


def sanitize_text(value: str) -> str:
    """Redact credentials and private keys from a string deterministically."""
    out = value
    for label, pattern in SECRET_REDACTION_PATTERNS:
        if label == "DB_URI_CREDS":
            out = pattern.sub(r"\1[REDACTED_DB_PASSWORD]\2", out)
        else:
            out = pattern.sub(f"[REDACTED_{label}]", out)
    return out


def sanitize_trace_obj(obj: Any) -> Any:
    """Recursively sanitize all string values inside a trace dictionary or list."""
    if isinstance(obj, str):
        return sanitize_text(obj)
    if isinstance(obj, list):
        return [sanitize_trace_obj(item) for item in obj]
    if isinstance(obj, dict):
        return {str(k): sanitize_trace_obj(v) for k, v in obj.items()}
    return obj


def normalize_status(raw_status: Optional[str]) -> str:
    """Normalize arbitrary framework status values into {'ok', 'running', 'error', 'skipped'}."""
    if not raw_status:
        return "ok"
    low = str(raw_status).strip().lower()
    if low in {"ok", "success", "passed", "completed", "done", "verified_pass", "initialized"}:
        return "ok"
    if low in {"error", "err", "failed", "failure", "exception", "critical", "fatal"}:
        return "error"
    if low in {"running", "in_progress", "pending", "active"}:
        return "running"
    if low in {"skipped", "cancelled", "canceled", "ignored"}:
        return "skipped"
    return "ok"


class ChronosTracer:
    """
    Production JSONL trajectory tracer for multi-agent swarms and graph workflows.
    Never mutates process working directory; supports deterministic clocks, batching,
    explicit flush(), parent/child DAG edges, state snapshots, and optional redaction.
    """

    def __init__(
        self,
        log_path: Union[str, pathlib.Path],
        *,
        run_id: Optional[str] = None,
        mode: str = "w",
        batch_size: int = 1,
        sanitize: bool = False,
        clock: Optional[Callable[[], str]] = None,
    ) -> None:
        if mode not in {"w", "a"}:
            raise ValueError(f"Unsupported file mode: {mode!r}; expected 'w' or 'a'")
        if batch_size < 1:
            raise ValueError("batch_size must be >= 1")

        self.log_path = pathlib.Path(log_path)
        self.run_id = run_id or f"run-{uuid.uuid4().hex[:12]}"
        self.batch_size = batch_size
        self.sanitize = sanitize
        self._clock = clock or (lambda: datetime.now(timezone.utc).isoformat().replace("+00:00", "Z"))
        self._lock = threading.Lock()
        self._buffer: List[str] = []
        self.step_index = 0
        self._initialized_file = False
        self._initial_mode = mode

        if mode == "a" and self.log_path.exists():
            existing = [ln for ln in self.log_path.read_text(encoding="utf-8").splitlines() if ln.strip()]
            self.step_index = len(existing)
            self._initialized_file = True

    def record_step(
        self,
        *,
        role: str,
        step_type: str = "AGENT_STEP",
        source: str = "MODEL",
        thinking: str = "",
        content: Optional[Dict[str, Any]] = None,
        state: Optional[Dict[str, Any]] = None,
        status: str = "ok",
        step_id: Optional[str] = None,
        parent_id: Optional[str] = None,
        timestamp: Optional[str] = None,
        duration_ms: Optional[float] = None,
        metadata: Optional[Dict[str, Any]] = None,
    ) -> Dict[str, Any]:
        with self._lock:
            idx = self.step_index
            sid = step_id or f"step-{idx}"
            entry: Dict[str, Any] = {
                "schema_version": "chronos.v2",
                "run_id": self.run_id,
                "step_index": idx,
                "step_id": sid,
                "parent_id": parent_id,
                "source": source,
                "type": step_type,
                "role": role,
                "status": normalize_status(status),
                "created_at": timestamp or self._clock(),
                "thinking": thinking or "",
                "content": content if content is not None else {},
                "state": state if state is not None else {},
            }
            if duration_ms is not None:
                entry["duration_ms"] = round(float(duration_ms), 3)
            if metadata:
                entry["metadata"] = metadata

            if self.sanitize:
                entry = sanitize_trace_obj(entry)

            self._buffer.append(json.dumps(entry, ensure_ascii=False, sort_keys=False))
            self.step_index += 1

            if len(self._buffer) >= self.batch_size:
                self._flush_locked()

            return entry

    def _flush_locked(self) -> int:
        if not self._buffer:
            if not self._initialized_file and self._initial_mode == "w":
                self.log_path.parent.mkdir(parents=True, exist_ok=True)
                self.log_path.write_text("", encoding="utf-8")
                self._initialized_file = True
            return 0

        self.log_path.parent.mkdir(parents=True, exist_ok=True)
        open_mode = "a" if self._initialized_file else self._initial_mode
        payload = "\n".join(self._buffer) + "\n"
        with self.log_path.open(open_mode, encoding="utf-8") as fh:
            fh.write(payload)
        count = len(self._buffer)
        self._buffer.clear()
        self._initialized_file = True
        return count

    def flush(self) -> int:
        """Flush buffered steps to disk deterministically."""
        with self._lock:
            return self._flush_locked()

    def close(self) -> None:
        self.flush()

    def __enter__(self) -> "ChronosTracer":
        return self

    def __exit__(self, exc_type: Any, exc: Any, tb: Any) -> None:
        self.flush()
