#!/usr/bin/env python3
"""
Synchronize Chronos Swarm Debugger JSONL sample files with embedded SAMPLES in index.html.
Guarantees zero drift between Python framework exporter outputs and built-in offline UI demos.

Usage:
  python3 scripts/sync_samples.py          # Regenerate sample_*.jsonl and update index.html
  python3 scripts/sync_samples.py --check  # Fail non-zero if sample_*.jsonl or index.html drifted
"""

from __future__ import annotations

import argparse
import json
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from integrations.anthropic_thinking_exporter import build_demo_trace as build_thinking_demo  # noqa: E402
from integrations.crewai_exporter import build_demo_trace as build_crewai_demo  # noqa: E402
from integrations.langgraph_exporter import build_demo_trace as build_langgraph_demo  # noqa: E402

BEGIN_MARKER = "/* __BEGIN_SYNCED_SAMPLES__ */"
END_MARKER = "/* __END_SYNCED_SAMPLES__ */"


def load_jsonl(path: pathlib.Path) -> list[dict]:
    return [json.loads(ln) for ln in path.read_text(encoding="utf-8").splitlines() if ln.strip()]


def render_samples_block(samples_map: dict[str, list[dict]]) -> str:
    serialized = json.dumps(samples_map, indent=2, ensure_ascii=False)
    return f"{BEGIN_MARKER}\n    const SAMPLES = {serialized};\n    {END_MARKER}"


def sync_all(check_only: bool = False) -> int:
    lg_path = ROOT / "sample_langgraph_chronos.jsonl"
    crew_path = ROOT / "sample_crewai_chronos.jsonl"
    claude_path = ROOT / "sample_claude_thinking.jsonl"
    swarm_path = ROOT / "sample_swarm_log.jsonl"
    index_path = ROOT / "index.html"

    if check_only:
        import tempfile
        with tempfile.TemporaryDirectory() as td:
            td_p = pathlib.Path(td)
            exp_lg = build_langgraph_demo(td_p / "lg.jsonl").read_text(encoding="utf-8")
            exp_crew = build_crewai_demo(td_p / "crew.jsonl").read_text(encoding="utf-8")
            exp_claude = build_thinking_demo(td_p / "claude.jsonl").read_text(encoding="utf-8")

        if lg_path.read_text(encoding="utf-8") != exp_lg:
            print("DRIFT: sample_langgraph_chronos.jsonl does not match langgraph_exporter output", file=sys.stderr)
            return 1
        if crew_path.read_text(encoding="utf-8") != exp_crew:
            print("DRIFT: sample_crewai_chronos.jsonl does not match crewai_exporter output", file=sys.stderr)
            return 1
        if claude_path.read_text(encoding="utf-8") != exp_claude:
            print("DRIFT: sample_claude_thinking.jsonl does not match anthropic_thinking_exporter output", file=sys.stderr)
            return 1
    else:
        build_langgraph_demo(lg_path)
        build_crewai_demo(crew_path)
        build_thinking_demo(claude_path)

    samples_map = {
        "langgraph": load_jsonl(lg_path),
        "crewai": load_jsonl(crew_path),
        "claude": load_jsonl(claude_path),
        "swarm": load_jsonl(swarm_path),
    }

    expected_block = render_samples_block(samples_map)
    html = index_path.read_text(encoding="utf-8")
    if BEGIN_MARKER not in html or END_MARKER not in html:
        print("ERROR: Sync markers missing from index.html", file=sys.stderr)
        return 1

    start_idx = html.index(BEGIN_MARKER)
    end_idx = html.index(END_MARKER) + len(END_MARKER)
    current_block = html[start_idx:end_idx]

    if check_only:
        if current_block != expected_block:
            print("DRIFT: Embedded SAMPLES in index.html do not match sample_*.jsonl files", file=sys.stderr)
            return 1
        print("OK: All sample_*.jsonl files and embedded SAMPLES in index.html are 100% synchronized.")
        return 0

    updated_html = html[:start_idx] + expected_block + html[end_idx:]
    index_path.write_text(updated_html, encoding="utf-8")
    print("Synchronized sample_*.jsonl and index.html SAMPLES successfully.")
    return 0


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--check", action="store_true", help="Verify zero drift without modifying files")
    args = parser.parse_args()
    return sync_all(check_only=args.check)


if __name__ == "__main__":
    raise SystemExit(main())
