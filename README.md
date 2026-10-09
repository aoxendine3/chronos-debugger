# ⏱️ Chronos Swarm Debugger v1.0.0

> **"Debug any AI swarm like you debug a distributed app."**  
> *Zero external dependencies. 100% client-side local scrubbing. Framework agnostic.*

![Chronos Swarm Architecture](https://raw.githubusercontent.com/aoxendine3/kaggle-benchmark-assets/main/xoras_toolkit_architecture_banner.png)

[![MIT License](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE)
[![Dual Commercial License](https://img.shields.io/badge/Dual_License-Commercial-emerald.svg)](LICENSE_COMMERCIAL.md)
[![CI Security Gauntlet](https://img.shields.io/badge/CI-GAUNTLET_PASSING-brightgreen.svg)](.github/workflows/chronos_ci.yml)
[![Air-Gap Audit](https://img.shields.io/badge/Air--Gap-100%25_VERIFIED-purple.svg)](tests/test_chronos_gauntlet.py)

---

## 🎯 Strategic Value Proposition

As autonomous agent swarms scale in enterprise environments, developers face non-deterministic state mutations, opaque internal reasoning monologues, and context degradation over 40+ tool calls.

**Chronos Swarm Debugger** provides frame-by-frame time-travel debugging for multi-agent systems:
- **Zero Cloud Dependence**: 100% air-gapped local browser execution (`index.html`).
- **Instant Shareable Traces**: Share encrypted, self-contained trace links (`🔗 Share Trace`).
- **Plug-and-Play Framework Exporters**: 1-line integrations for **LangGraph**, **CrewAI**, and **Claude Extended Thinking**.
- **Hardened Automated Gauntlet**: Native PyTest suite (`tests/test_chronos_gauntlet.py`) enforcing zero XSS script leakage, prototype pollution defense, and zero external network calls.

---

## 👥 Built for 3 Target Buyer Personas

<div align="center">

| 🔬 **AI Research Teams** | 🛠️ **Framework Developers** | 🏢 **Enterprise AI Product Teams** |
| :--- | :--- | :--- |
| Inspect attention sink decay & Claude 3.5 Sonnet extended reasoning blocks. | 1-line SDK exporters for LangGraph, CrewAI, AutoGen, and custom Python swarms. | Complete air-gapped privacy, Ed25519 trace receipts, and SIEM integration. |

</div>

---

## 📊 Trajectory & Workflow Architecture

![Chronos Workflow Chart](https://raw.githubusercontent.com/aoxendine3/kaggle-benchmark-assets/main/xoras_sentinel_workflow_chart.png)

---

## ⚡ Quickstart

### 1. Standalone Browser UI (Instant Setup)

```bash
git clone https://github.com/aoxendine3/chronos-debugger.git
cd chronos-debugger
open index.html
```

Drag and drop any `.jsonl` transcript file into the browser window or select built-in sample trajectories to start scrubbing immediately.

---

### 2. Run Automated Security Gauntlet

```bash
pytest tests/test_chronos_gauntlet.py -v
```

---

### 3. Framework Exporter Integrations

#### **LangGraph Node Integration**
```python
from integrations.langgraph_exporter import ChronosLangGraphExporter

exporter = ChronosLangGraphExporter("chronos_run.jsonl")

# Record node state execution
exporter.record_node_execution(
    node_name="PlannerAgent",
    input_state={"query": "Synthesize Q3 market trend"},
    output_state={"plan": ["fetch_news", "summarize_sentiment"]},
    reasoning="Query requires multi-source web retrieval and sentiment extraction."
)
```

#### **CrewAI Task Integration**
```python
from integrations.crewai_exporter import ChronosCrewAIExporter

exporter = ChronosCrewAIExporter("chronos_run.jsonl")

# Record task execution step
exporter.record_task_step(
    agent_role="Senior Research Analyst",
    task_description="Analyze competitive landscape",
    task_output="Identified key market trends.",
    internal_thoughts="Scraped 15 market reports."
)
```

#### **Anthropic Claude Thinking Exporter**
```python
from integrations.anthropic_thinking_exporter import ChronosClaudeThinkingExporter

exporter = ChronosClaudeThinkingExporter("chronos_run.jsonl")

exporter.record_thinking_step(
    role="CodeArchitect",
    prompt="Design zero-copy SHM buffer",
    thinking_content="Using POSIX shm_open and mmap with std::atomic flags for 128-byte alignment.",
    response_text="Here is the zero-copy C implementation..."
)
```

---

## 💳 Commercial & Pricing Tiers

| Feature | **Community (Open Source)** | **Pro Tier** | **Enterprise Tier** |
| :--- | :---: | :---: | :---: |
| **Price** | **$0 / free** | **$29 / month** | **$199 / month** |
| **Local Browser Scrubber (`index.html`)** | ✅ Unlimited | ✅ Unlimited | ✅ Unlimited |
| **Framework Exporters** | ✅ Included | ✅ Included | ✅ Included |
| **Cloud Log Storage & Hosted Share Links** | ❌ Local Only | ✅ Hosted Cloud | ✅ Dedicated VPC |
| **Real-time Failure Alerts & SIEM** | ❌ | ✅ Email / Slack | ✅ Webhook + SIEM |
| **Ed25519 Cryptographic Verification** | ❌ | ❌ | ✅ Full Evidence Audit |
| **Support & SLA** | Community | Priority Email | 24/7 Dedicated SLA |
| **Subscription Link** | *Included Free* | [**Subscribe Pro ($29/mo)**](https://buy.stripe.com/eVq00jcRof7W3jp158dIA00) | [**Subscribe Enterprise ($199/mo)**](https://buy.stripe.com/eVq00jcRof7W3jp158dIA00) |

---

## 📁 Executive & Founder Documentation

Explore the strategic M&A and GTM documentation in the [`docs/`](docs/) directory:
- 🎯 [**Ruthless Founder Strategy Memo**](docs/RUTHLESS_FOUNDER_STRATEGY_MEMO.md): 30-day GTM master strategy memo & category positioning.
- 📊 [**Acquisition Pitch Deck Outline**](docs/ACQUISITION_PITCH_DECK_OUTLINE.md): 10-slide enterprise M&A pitch deck ($8M – $25M target valuation).
- 🚀 [**30-Day Launch Execution Plan**](docs/LAUNCH_PLAN_30_DAYS.md): Day-by-day HackerNews, Reddit, and commercial conversion roadmap.

---

## 📜 Licensing & Defensibility

Chronos Swarm Debugger is dual-licensed under:
1. **MIT License**: Free for open-source, personal, and internal enterprise usage. See [LICENSE](LICENSE).
2. **Commercial License**: Required for commercial embedding into third-party SaaS products or re-selling as a managed hosted platform. See [LICENSE_COMMERCIAL.md](LICENSE_COMMERCIAL.md).

---

## 🛡️ Governance & Security Assurance

Developed under the **XORAS Systems Lead 9 Council Governance Protocol**:
- **Verification Lead**: William Vance (Falsification Auditor)
- **Clinical Lead**: Dr. Clara (Human Safety Shield)
- **Architect Lead**: Maxx (Bare-Metal Systems Engineering)
- **Project Lead**: Jarvis (Swarm Orchestrator)

*© 2026 XORAS Systems. All Rights Reserved.*
