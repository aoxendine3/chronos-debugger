# Chronos Swarm Debugger

[![MIT License](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE)
[![CI](https://github.com/aoxendine3/chronos-debugger/actions/workflows/chronos_ci.yml/badge.svg)](https://github.com/aoxendine3/chronos-debugger/actions/workflows/chronos_ci.yml)

A local, single-file HTML5 trajectory visualizer (`index.html`) and Python JSONL exporter toolkit for inspecting multi-agent execution logs step by step.

## What It Does

- Parses `.jsonl` agent step transcripts locally in the browser using `FileReader` and `JSON.parse`.
- Provides a step scrubber, play/pause playback, role/keyword filtering, and error step highlighting.
- Displays agent reasoning (`thinking`) and state payloads (`content`) using HTML escaping (`escapeHtml`) checked by [`tests/test_chronos_gauntlet.py`](tests/test_chronos_gauntlet.py).
- Contains zero external `<script src="http...">` or `<link href="http...">` tags in `index.html`, checked by [`test_airgap_isolation`](tests/test_chronos_gauntlet.py#L17).
- Includes a clipboard helper (`generateShareLink` + `loadTraceFromHash`) that encodes and restores unencrypted traces via `#trace=<base64>` URL fragments (up to 64 KB).

## Open the Debugger

```bash
git clone https://github.com/aoxendine3/chronos-debugger.git
cd chronos-debugger
open index.html
```

Drag and drop any `.jsonl` file into the browser window, or click **LangGraph Sample**, **CrewAI Sample**, or **Claude Thinking** in the header to view built-in sample trajectories.

## Run Tests

```bash
pytest tests/test_chronos_gauntlet.py -v
```

What the current tests verify:
- `test_airgap_isolation`: no `http://` or `https://` `<script src>` or `<link href>` attributes in `index.html`.
- `test_xss_sanitization_in_html`: `escapeHtml()` is defined and applied to rendered inspector and timeline fields in `index.html`.
- `test_python_exporters_integrity`: all Python exporters in `integrations/` run with exit code `0`.
- `test_sample_swarm_log_validity`: `sample_swarm_log.jsonl` parses as valid JSONL with expected fields.

## Framework Exporters

### LangGraph (`integrations/langgraph_exporter.py`)

```python
from integrations.langgraph_exporter import ChronosLangGraphExporter

exporter = ChronosLangGraphExporter("chronos_langgraph_run.jsonl")
exporter.record_node_execution(
    node_name="PlannerAgent",
    input_state={"query": "Synthesize Q3 market trend"},
    output_state={"plan": ["fetch_news", "summarize_sentiment"]},
    reasoning="Query requires multi-source web retrieval and sentiment extraction.",
)
```

### CrewAI (`integrations/crewai_exporter.py`)

```python
from integrations.crewai_exporter import ChronosCrewAIExporter

exporter = ChronosCrewAIExporter("chronos_crewai_run.jsonl")
exporter.record_task_step(
    agent_role="Senior Research Analyst",
    task_description="Analyze competitive landscape",
    task_output="Identified primary market trends.",
    internal_thoughts="Reviewed 15 public reports.",
)
```

### Anthropic Extended Thinking (`integrations/anthropic_thinking_exporter.py`)

```python
from integrations.anthropic_thinking_exporter import ChronosClaudeThinkingExporter

exporter = ChronosClaudeThinkingExporter("chronos_claude_thinking.jsonl")
exporter.record_thinking_step(
    role="CodeArchitect",
    prompt="Design a ring buffer",
    thinking_content="Compare lock-free single-producer/single-consumer indexing.",
    response_text="Implementation notes...",
)
```

## Roadmap

Features not yet implemented in this repository:
- Full-trace encrypted share links (current `generateShareLink` / `loadTraceFromHash` uses unencrypted Base64 `#trace=` fragments up to 64 KB).
- Runtime network-blocking CSP headers and automated prototype-pollution regression tests.
- Ed25519 trace signing and verification (per-deployment keys stored outside the repo).
- Hosted trace storage and webhook/SIEM alerting.

## License

Licensed under the [MIT License](LICENSE).

## Contributing

See [CONTRIBUTING.md](CONTRIBUTING.md), [CODE_OF_CONDUCT.md](CODE_OF_CONDUCT.md), and [SECURITY.md](SECURITY.md).
