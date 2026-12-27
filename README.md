# Smart Incident Intelligence Agent

### Evidence-Grounded AI Incident Investigation & Root Cause Analysis

An AI-powered incident investigation system that investigates abnormal data-platform behaviour, correlates evidence across multiple sources, identifies potential root causes, and prepares human-reviewable remediation packages.

Built with Python 3.11 and Google Gemini, the system combines AI-assisted investigation with a deterministic fallback engine to maintain investigation capability during model-provider failures.

**Core principle: Every diagnosis must be supported by retrieved evidence.**

---

## Overview

Modern data platforms generate large volumes of logs, configuration changes, pipeline events and operational alerts. When failures occur, engineers must manually correlate these signals to identify the underlying cause.

This process can be time-consuming, especially when evidence is distributed across multiple systems or when an alert does not represent a genuine incident.

Smart Incident Intelligence Agent aims to simplify this investigation process.

Instead of generating a diagnosis from an alert alone, the agent collects evidence through read-only investigation tools, examines relationships between observations, and produces a structured incident report with traceable evidence references.

The system also includes a Python-based fallback investigation mechanism for situations where the Gemini API is unavailable.

## Key Features

- **AI-assisted investigation:** Uses Google Gemini to analyse incident evidence.
- **Multi-source evidence collection:** Investigates alerts, logs, pipeline configurations, Git changes, data lineage and historical incidents.
- **Evidence-grounded diagnosis:** Connects root-cause hypotheses to actual retrieved evidence.
- **Deterministic fallback:** Provides a local investigation path when Gemini is unavailable.
- **False-alarm analysis:** Evaluates whether abnormal signals represent genuine incidents or expected operational activity.
- **Security guardrails:** Masks sensitive information and treats external log and commit content as untrusted data.
- **Read-only architecture:** Investigation tools do not perform operational mutations.
- **Human-reviewable approval packages:** Structures proposed remediation for engineering review.
- **Investigation traces:** Records tool calls and evidence references for auditability.

## Architecture

```text
             INCIDENT ALERT
                   |
                   v
          INVESTIGATION AGENT
                   |
                   v
        READ-ONLY EVIDENCE TOOLS
                   |
       +-----------+-----------+
       |           |           |
       v           v           v
      Logs      Pipeline     Git Changes
                Config
       |           |           |
       +-----------+-----------+
                   |
       +-----------+-----------+
       |           |           |
       v           v           v
     Lineage    Alert       Historical
               Context      Incidents
                   |
                   v
          EVIDENCE COLLECTION
                   |
                   v
           GEMINI INVESTIGATION
                   |
          +--------+--------+
          |                 |
          v                 v
     VALID RESPONSE    PROVIDER FAILURE
          |                 |
          |                 v
          |          PYTHON FALLBACK
          |                 |
          +--------+--------+
                   |
                   v
          REPORT VALIDATION
                   |
                   v
           INCIDENT REPORT
                   |
                   v
        HUMAN REVIEW / APPROVAL
                   |
                   v
         REMEDIATION PROPOSAL
```

*Architecture diagram represents the intended workflow. Consult the implementation and design document for the currently implemented validation and fallback behaviour.*

## Investigation Tools

The agent uses six read-only tools:

| Tool | Responsibility |
|---|---|
| `get_alert_context` | Retrieves the original incident alert and context |
| `query_logs` | Collects relevant operational log evidence |
| `get_pipeline_config` | Retrieves pipeline configuration |
| `get_git_diff` | Inspects recent code or configuration changes |
| `get_lineage` | Examines upstream and downstream data relationships |
| `search_past_incidents` | Retrieves historical incidents for comparison |

Each tool call receives a trace identifier such as `TC-001`, allowing evidence references to be connected to the investigation record.

## How It Works

**1. Incident observation**

The system receives an incident scenario containing an abnormal operational signal.

**2. Evidence collection**

The investigation tools retrieve relevant information from the simulated operational environment.

**3. Evidence analysis**

The agent examines relationships between the alert, logs, configuration, code changes, lineage and historical incidents.

**4. AI investigation**

Google Gemini analyses the collected evidence and generates a structured investigation result.

**5. Fallback investigation**

If Gemini is unavailable, the local Python fallback attempts to produce an evidence-based result without depending on the external model.

**6. Report generation**

The system prepares an incident report, supporting evidence references and a human-reviewable remediation package.

## Example Investigation Scenarios

### Scenario 1: Schema Drift

**Problem:** An upstream data field changes while a downstream pipeline continues expecting the previous field name.

The investigation examines:
- Missing-field errors in operational logs.
- Expected fields in pipeline configuration.
- Recent Git changes.
- Data lineage and historical incident evidence.

**Expected investigation outcome:** Identify a potential schema mismatch and explain the evidence supporting the hypothesis.

### Scenario 2: False Alarm

**Problem:** CPU utilisation increases during a scheduled data backfill operation.

The investigation examines:
- CPU-related alert information.
- Scheduled workload configuration.
- Backfill completion evidence.
- Error logs and recovery observations.
- Historical incident comparisons.

**Expected investigation outcome:** Determine whether the available evidence supports a benign scheduled workload or requires further investigation.

*These scenarios are simulated demonstrations, not production incident integrations.*

## Reliability and Safety

### Provider-independent fallback

External AI services can experience rate limits, temporary outages and server errors.

The system includes a Python fallback investigation path so that a provider failure does not automatically prevent an investigation result.

### Read-only investigation

The system is designed to inspect evidence rather than modify production infrastructure.

It does not automatically:
- Modify pipeline configurations.
- Deploy code changes.
- Restart production services.
- Delete or alter operational data.

### Security guardrails

- Sensitive information masking.
- Untrusted-data handling for external logs and commit content.
- Restricted read-only tool access.
- Evidence traceability.

### Human oversight

The agent prepares remediation recommendations for engineering review. Human engineers remain responsible for approving and executing operational changes.

## Technology Stack

| Technology | Purpose |
|---|---|
| Python | Core application and fallback logic |
| Google Gemini | AI-assisted investigation |
| Google GenAI SDK | Gemini integration |
| JSON | Scenario definitions and structured reports |
| Pytest | Automated testing |
| Git & GitHub | Version control |

## Project Structure

```text
smart-incident-agent/
│
├── agent/
│   ├── graph.py
│   └── prompts.py
│
├── tools/
│   ├── readonly_tools.py
│   └── guardrails.py
│
├── scenarios/
│   ├── schema_drift.json
│   └── false_alarm.json
│
├── tests/
├── outputs/
├── run.py
├── requirements.txt
└── README.md
```

## Installation and Setup

**Prerequisites**
- Python version compatible with the project dependencies.
- Git.
- Google Gemini API key for AI-powered investigation.

**1. Clone the repository**

```bash
git clone https://github.com/kumaran-neotech/smart-incident-agent.git
cd smart-incident-agent
```

**2. Install dependencies**

```bash
python -m pip install -r requirements.txt
```

**3. Configure environment variables**

Create a `.env` file in the project root:

```env
GEMINI_API_KEY=your_api_key_here
```

Never commit your API key or other secrets.

**4. Run an investigation**

```bash
python run.py --scenario schema_drift
```

Run all four included scenarios:

```bash
python run.py --scenario schema_drift
python run.py --scenario false_alarm
python run.py --scenario auth_permission_failure
python run.py --scenario api_rate_limit_injection
python run.py --bundle path/to/incident_bundle.json
```

Gemini uses `gemini-2.5-flash` first, `gemini-3.5-flash-lite` as fallback, and `temperature=0.0`. Without a usable API key, the deterministic Python playbook fallback runs automatically.

Launch the live human-review UI:

```bash
streamlit run app.py
```

For a one-command container setup:

```bash
docker build -t smart-incident-agent .
docker run --rm -p 8501:8501 smart-incident-agent
```

Setup scripts: [PowerShell](scripts/setup.ps1) and [shell](scripts/setup.sh). See the [MIT License](LICENSE) and [bundle format](docs/BUNDLE_FORMAT.md). The ten read-only tools cover alerts, logs, configs, Git, lineage, history, metrics, run history, data samples, and safe repository snippets.

Python 3.11 is the tested runtime. Python 3.13 may fail with pinned dependency wheels; use the Dockerfile or setup scripts with Python 3.11.

See the [design document](docs/DESIGN_DOCUMENT.md), [benchmark results](docs/BENCHMARK_RESULTS.md), and [blind evaluation input guide](eval/blind/README.md).

The UI loads existing JSON artifacts by default or runs a read-only investigation live. Approval decisions are recorded only in Streamlit session state; no remediation is ever applied.

**5. Run tests**

```bash
python -m pytest -v
```

## Outputs

The application generates investigation artefacts under the `outputs/` directory.

Depending on the implemented report writer, these may include:

- Structured incident reports.
- Human-reviewable approval packages.
- Investigation traces.
- Evidence references and tool-call records.
- One-screen Markdown approval packages with collapsible evidence details and a human approval gate.

Inspect the generated files to understand how the agent reached its conclusion.

## Documentation

Additional technical documentation:

- [System Design](docs/DESIGN_DOCUMENT.md)
- [Approval Package](docs/APPROVAL_PACKAGE.md)
- [Investigation Traces](docs/REASONING_TRACES.md)
- [AI Usage Declaration](docs/AI_USAGE_DECLARATION.md)

## Current Limitations

- Demonstration scenarios use simulated operational data.
- Production observability integrations are not established.
- Investigation quality depends on the evidence retrieved.
- External Gemini availability may affect AI-assisted investigation.
- A fallback result is not a substitute for human engineering judgement.
- Automated remediation is outside the read-only system's scope.

## Future Scope

- Integration with real observability platforms.
- Support for additional incident categories.
- Stronger contradiction detection and evidence validation.
- Improved incident correlation across multiple services.
- Historical incident knowledge retrieval.
- Interactive investigation dashboard.
- Human-approved remediation workflows.
- Automated regression testing and continuous integration.

## Project Objective

To explore how AI agents can make incident investigation more explainable, reliable and evidence-driven while keeping operational decisions under human control.

---

**Repository:** https://github.com/kumaran-neotech/smart-incident-agent

**Developed as an AI engineering project exploring agentic workflows, evidence-grounded reasoning and reliable incident investigation.**
