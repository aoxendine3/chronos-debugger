# ⏱️ Chronos Swarm Debugger v1.0.0

> **Time-Travel Trajectory Debugging for Multi-Agent AI Swarms**  
> *Zero external dependencies. 100% client-side local scrubbing. Framework agnostic.*

![Chronos Swarm Architecture](https://raw.githubusercontent.com/aoxendine3/kaggle-benchmark-assets/main/xoras_toolkit_architecture_banner.png)

---

## 🚀 Overview

**Chronos Swarm Debugger** is an ultra-lightweight, zero-dependency visual debugger built specifically for multi-agent systems, autonomous swarms, and extended reasoning models. 

When building complex agentic pipelines with framework primitives like **LangGraph**, **CrewAI**, or **Anthropic Claude**, traditional logging tools fall short. They obscure internal monologues, context state mutations, and agent handoffs. Chronos solves this by providing a time-travel scrubber interface that replays agent execution steps turn-by-turn.

---

## ✨ Key Features

- **⏱️ Time-Travel State Scrubber**: Slide through execution trajectories step-by-step with play/pause playback and step inspection.
- **🧠 Monologue & Thinking Inspector**: Native visual rendering for Claude 3.5 Sonnet extended reasoning blocks and agent internal monologues.
- **🔒 Air-Gapped & 100% Private**: Runs entirely inside your browser (`index.html`) with zero CDN dependencies, network calls, or cloud telemetry.
- **🔌 Framework Exporters**: One-line Python exporters for **LangGraph**, **CrewAI**, and **Anthropic Claude** API logs.
- **⚡ Heavy Payload Performance**: Renders 1,000+ turn agent transcripts instantaneously without DOM sluggishness.

---

## 📊 Workflow & Trajectory Visualizer

![Chronos Workflow Chart](https://raw.githubusercontent.com/aoxendine3/kaggle-benchmark-assets/main/xoras_sentinel_workflow_chart.png)

---

## ⚡ Quickstart

### 1. Standalone Browser UI (Instant Setup)
Simply download or clone this repository, then open `index.html` directly in your browser:

```bash
git clone https://github.com/aoxendine3/chronos-debugger.git
cd chronos-debugger
open index.html
```

Drag and drop any `.jsonl` transcript file into the browser window to start debugging immediately.

---

### 2. Framework Integration Exporters

#### **LangGraph Integration**
Export LangGraph node state transitions into Chronos `.jsonl` transcripts:

```python
from integrations.langgraph_exporter import ChronosLangGraphExporter

exporter = ChronosLangGraphExporter("chronos_run.jsonl")

# Record node execution in your graph
exporter.record_node_execution(
    node_name="PlannerAgent",
    input_state={"query": "Synthesize Q3 market trend"},
    output_state={"plan": ["fetch_news", "summarize_sentiment"]},
    reasoning="Query requires multi-source web retrieval and sentiment extraction."
)
```

#### **CrewAI Integration**
Capture CrewAI agent tasks and internal thoughts:

```python
from integrations.crewai_exporter import ChronosCrewAIExporter

exporter = ChronosCrewAIExporter("chronos_run.jsonl")

# Record task execution
exporter.record_task_step(
    agent_role="Senior Research Analyst",
    task_description="Analyze competitive landscape",
    task_output="Identified key market trends.",
    internal_thoughts="Scraped 15 market reports."
)
```

#### **Anthropic Claude Extended Thinking Exporter**
Capture Claude reasoning blocks:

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

Choose the edition that fits your development scale:

| Feature | **Community (Open Source)** | **Pro Tier** | **Enterprise Tier** |
| :--- | :---: | :---: | :---: |
| **Price** | **$0 / free** | **$29 / month** | **$199 / month** |
| **Local Browser Scrubber (`index.html`)** | ✅ Unlimited | ✅ Unlimited | ✅ Unlimited |
| **Framework Exporters** | ✅ Included | ✅ Included | ✅ Included |
| **Cloud Log Storage & Team Sharing** | ❌ Local Only | ✅ Hosted Cloud | ✅ Dedicated VPC |
| **Real-time Failure Alerts & SIEM** | ❌ | ✅ Email / Slack | ✅ Webhook + SIEM |
| **Ed25519 Cryptographic Verification** | ❌ | ❌ | ✅ Full Evidence Audit |
| **Support & SLA** | Community | Priority Email | 24/7 Dedicated SLA |
| **Subscription Link** | *Included Free* | [**Subscribe Pro ($29/mo)**](https://buy.stripe.com/eVq00jcRof7W3jp158dIA00) | [**Subscribe Enterprise ($199/mo)**](https://buy.stripe.com/eVq00jcRof7W3jp158dIA00) |

---

## 📜 Licensing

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
