# Chronos Swarm Debugger (`v2.0.0`)

[![MIT License](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE)
[![CI](https://github.com/aoxendine3/chronos-debugger/actions/workflows/chronos_ci.yml/badge.svg)](https://github.com/aoxendine3/chronos-debugger/actions/workflows/chronos_ci.yml)

An offline, single-file HTML5 trajectory, state-diff, and DAG debugger ([`index.html`](index.html)) paired with a deterministic Python JSONL tracing SDK ([`integrations/`](integrations/)) for debugging multi-agent workflows (LangGraph, CrewAI, and Extended Thinking traces).

---

## Key Capabilities

1. **Zero-Network Air-Gapped UI (`index.html`):**
   - Enforces `Content-Security-Policy: default-src 'none'; script-src 'unsafe-inline'; style-src 'unsafe-inline'; img-src data:;` inside the HTML header so the browser blocks all outbound network requests (`fetch`, `XMLHttpRequest`, `WebSocket`, external scripts/fonts/stylesheets).
   - Supports full-window **drag-and-drop**, local file picker (`.jsonl`, `.json`, `.log`, `.txt`), and raw JSONL clipboard paste.
2. **Visible Source Provenance & Line-Level Parse Diagnostics:**
   - Displays loaded filename, detected trace format (`Chronos v2`, `LangGraph`, `CrewAI`, `Extended Thinking`, or `Agent JSONL`), **accepted valid step count**, and **rejected line count** with an expandable drawer showing exact line numbers and validation reasons.
3. **True Time-Travel State Comparison (`State Diff`):**
   - Reconstructs cumulative state along parent-child step lineage and computes structural key-by-key **Before → After** diffs (`+added`, `~changed`, `-removed`, `=unchanged`) against either the parent step or any user-selected baseline step.
4. **Interactive Branching Execution Graph (`DAG`):**
   - Renders parent-child forks, retries, error nodes, and joins (`parent_id` → `step_id`) as an interactive SVG directed acyclic graph—click or press `Enter` on any node to jump directly to that step.
5. **Virtualized Timeline & Full-Payload Search (`10,000+` Steps):**
   - Fixed-stride viewport virtualization renders `< 40` live `.step-item` DOM nodes regardless of trace length (`5,000+` steps load in `< 150 ms`).
   - Searches across `role`, `source`, `type`, `status`, `step_id`, `parent_id`, `run_id`, `created_at`, `thinking`, `content`, and `state`, with quick filter chips (`All`, `Errors`, `Branches`, `Thinking`, `State`).
6. **Sanitized JSONL Export & Informed-Consent Sharing:**
   - **Export Sanitized (`🧹 Export Sanitized`):** Redacts AWS, Stripe, Anthropic, OpenAI, GitHub PAT, Google, Slack, HuggingFace, npm, Bearer tokens, DB URI passwords, and PEM private keys into `[REDACTED_<TYPE>]` and downloads `<trace>.sanitized.jsonl`.
   - **Consent-Gated Share (`🔗 Share Trace`):** Never modifies `window.location.hash` or the clipboard without explicit informed consent, scrubs detected credentials by default, and includes a one-click `#trace` URL cleaner.
7. **Keyboard Navigation, Accessibility & Responsive Layout:**
   - Shortcuts: `↑`/`↓` or `k`/`j` (step), `Home`/`End`, `Space` (play/pause), `/` (search), `d` (State Diff), `g` (Execution DAG), `Escape` (close modal/drawer).
   - WCAG ARIA roles (`listbox`, `tablist`, `dialog`, `aria-live`), `:focus-visible` outlines, mobile/narrow stacked layout (`<= 900px`), and `prefers-reduced-motion` support.

---

## Quick Start

```bash
git clone https://github.com/aoxendine3/chronos-debugger.git
cd chronos-debugger
open index.html
```

Drop any `.jsonl` file onto the page, paste raw JSONL via **📋 Paste**, or click **LangGraph DAG**, **CrewAI**, or **Thinking** in the header.

---

## Deterministic Python Tracing SDK & Framework Exporters

All exporters build on [`integrations/chronos_sdk.py`](integrations/chronos_sdk.py) (`ChronosTracer`), supporting explicit output paths (**zero working-directory mutation**), deterministic caller timestamps/clocks, `run_id`, `step_id`, `parent_id` branching lineage, normalized `status` (`ok` | `running` | `error` | `skipped`), `state` snapshots, thread-safe batching, explicit `flush()`, and automatic secret redaction (`sanitize=True`).

### LangGraph & Callback Handler ([`integrations/langgraph_exporter.py`](integrations/langgraph_exporter.py))

```python
from integrations import ChronosLangGraphExporter, LangGraphChronosCallbackHandler

with ChronosLangGraphExporter("run.jsonl", run_id="lg-prod-01", batch_size=10, sanitize=True) as exporter:
    exporter.record_node_execution(
        node_name="PlannerAgent",
        input_state={"query": "Synthesize Q3 trends"},
        output_state={"plan": ["fetch_filings", "verify_metrics"]},
        reasoning="Forking into two parallel retrieval workers.",
        step_id="plan-0",
        parent_id=None,
    )
    # Or attach LangGraphChronosCallbackHandler(exporter) directly to graph callbacks
```

### CrewAI & Step Callback ([`integrations/crewai_exporter.py`](integrations/crewai_exporter.py))

```python
from integrations import ChronosCrewAIExporter, CrewAIChronosStepCallback

with ChronosCrewAIExporter("crew_run.jsonl", sanitize=True) as exporter:
    step_hook = CrewAIChronosStepCallback(exporter)
    exporter.record_task_step(
        agent_role="Security Reviewer",
        task_description="Audit trace redaction",
        task_output="All secrets scrubbed.",
        state={"phase": "verified", "approved": True},
    )
```

### Extended Thinking ([`integrations/anthropic_thinking_exporter.py`](integrations/anthropic_thinking_exporter.py))

```python
from integrations import ChronosClaudeThinkingExporter

with ChronosClaudeThinkingExporter("thinking_run.jsonl") as exporter:
    exporter.record_thinking_step(
        role="SystemsArchitect",
        prompt="Design virtualized timeline",
        thinking_content="Use fixed 68px row height with 6-row overscan...",
        final_response="Virtualized viewport active.",
    )
```

### Synchronizing Built-In UI Samples With Exporters

Built-in offline samples inside [`index.html`](index.html) are generated directly from the Python exporters via [`scripts/sync_samples.py`](scripts/sync_samples.py) and enforced in CI:

```bash
python3 scripts/sync_samples.py          # Regenerate sample_*.jsonl and sync index.html
python3 scripts/sync_samples.py --check  # Fail non-zero if any sample drifted
```

---

## Testing & Verification

```bash
pip install -e ".[dev]"
playwright install chromium
pytest tests/ -v
```

Test suites:
- [`tests/test_chronos_gauntlet.py`](tests/test_chronos_gauntlet.py): Air-gap isolation, CSP & forbidden-sink checks, HTML escaping, prototype-pollution guards, `.gitignore` rules, and 40-char SHA-pinned CI actions.
- [`tests/test_exporters_and_sdk.py`](tests/test_exporters_and_sdk.py): Exporter byte-determinism, batching/flushing, zero `cwd` mutation, LangGraph/CrewAI callback handlers, secret redaction, and sample parity (`sync_samples.py --check`).
- [`tests/test_browser_e2e.py`](tests/test_browser_e2e.py): Real headless Chromium Playwright E2E verification of drag-and-drop, accepted/rejected parse diagnostics, deep payload search, Before→After State Diff, SVG DAG branch navigation, 5,000-step virtualization (`< 50` DOM rows), consent-gated secret-scrubbed URL sharing, empty-step inspector fallback, keyboard shortcuts, and 375px mobile viewport.

---

## Privacy & Threat Model

See [`SECURITY.md`](SECURITY.md) for the complete local threat model, CSP enforcement details, and `#trace=` URL fragment handling rules.
