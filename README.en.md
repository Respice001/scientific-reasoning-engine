<div align="center">

<img src="assets/sre.png" width="116" alt="Scientific Reasoning Engine logo" />

# Scientific Reasoning Engine

**Get a little more out of ChatGPT Instant.**

*A personal collection of scientific reasoning and verification skills, built by LLMs.*

![Version 0.15.1](https://img.shields.io/badge/version-0.15.1-075E68?style=flat-square)
![20 skills](https://img.shields.io/badge/skills-20-112D43?style=flat-square)
![Python 3.10+](https://img.shields.io/badge/Python-3.10%2B-306998?style=flat-square)
![Personal project](https://img.shields.io/badge/personal-project-64748B?style=flat-square)
![LLM built](https://img.shields.io/badge/development-by%20LLM-075E68?style=flat-square)

[日本語](README.md) · English

[Overview](#overview) · [Architecture](#architecture) · [Example](#example) · [Getting started](#getting-started) · [Evaluation](#evaluation)

</div>

---

## Overview

**Scientific Reasoning Engine (SRE)** is a personal plugin I made to get more out of everyday use of ChatGPT Instant.

### Why I made it

> Could I get a little more depth from Instant while saving my allowance for higher-reasoning models?

It started with that rather frugal idea. I am an amateur, neither a researcher nor a software engineer. I delegate all plugin development to LLMs. My role is to describe what I want the plugin to do, use it, and ask for improvements.

SRE brings together procedures that may help with scientific and technical questions, such as generating hypotheses, testing counterarguments, checking calculations and consulting sources. If it helps me get more satisfactory answers from Instant in everyday use, that is enough.

### Design principles

| Principle | Approach |
| :--- | :--- |
| **Creativity** | Explore competing mechanisms, cross-domain analogies and alternative formulations of the question. |
| **Identifiability** | Identify conditions that yield distinct predictions and observations that discriminate between hypotheses. |
| **Scientific validity** | Check counterexamples, primary sources, units, boundary conditions, confounding and independent calculations where appropriate. |
| **Resource efficiency** | Answer simple questions directly and prioritize checks that could change the conclusion. |
| **Traceability** | Record evidence, assumptions, calculations and unresolved questions for later sessions. |

## Architecture

SRE contains 20 natural-language skills and Python utilities for structured analysis, numerical checks, evaluation and session records. The diagram illustrates a possible workflow for a complex scientific question. Selected steps depend on the request and capabilities available in the host environment.

```mermaid
flowchart TD
    A["Scientific question / Observation"] --> B{"Task selection"}
    B -->|Simple| C["Direct answer"]
    B -->|Complex| D["Frame · Objectives · Constraints"]
    D --> E["Discovery · Competing hypotheses"]
    E --> F["Evidence · Quantitative checks · Deduction"]
    F --> G{"Review · Discriminating predictions"}
    G -->|New evidence or counterexample| E
    G -->|Stop condition| H["Conditional conclusion · Next test"]
    H --> I["Session state / Handoff"]
```

The host's Python environment is used for calculations when available. Alternative procedures are provided when packaged utilities cannot be executed. SRE itself does not modify model weights, invoke additional agents or call external paid APIs.

### Capability map

| Area | Skills |
| :--- | :--- |
| **Routing and framing** | [SRE](skills/sre/SKILL.md) · [Frame](skills/sre-frame/SKILL.md) · [Question](skills/sre-question/SKILL.md) |
| **Discovery** | [Hypotheses](skills/sre-hypotheses/SKILL.md) · [Evolution](skills/sre-evolution/SKILL.md) · [Reframe](skills/sre-reframe/SKILL.md) · [Question Evolution](skills/sre-question-evolution/SKILL.md) |
| **Theory and verification** | [Deduction](skills/sre-deduction/SKILL.md) · [Cross-Examination](skills/sre-cross-examination/SKILL.md) · [Quant](skills/sre-quant/SKILL.md) · [Evidence](skills/sre-evidence/SKILL.md) |
| **Diagnosis and audit** | [Anomaly](skills/sre-anomaly/SKILL.md) · [Diagnosis](skills/sre-diagnosis/SKILL.md) · [Model Audit](skills/sre-model-audit/SKILL.md) · [Experimental Audit](skills/sre-experimental-audit/SKILL.md) · [Meta](skills/sre-meta/SKILL.md) · [Review](skills/sre-review/SKILL.md) |
| **Integration and records** | [Synthesis](skills/sre-synthesis/SKILL.md) · [State](skills/sre-state/SKILL.md) · [Visual](skills/sre-visual/SKILL.md) |

## Example

### Concentration and pollutant mass flux

> Can mean concentration alone describe a pollutant load? Evaluate the role of temporal alignment between measurements of flow and concentration.

Consider the following synthetic data for two intervals of equal duration.

| Interval | Flow $Q$ (m³/s) | Concentration $C$ (mg/L) | Mass flux $QC$ (g/s) |
| :---: | ---: | ---: | ---: |
| 1 | 1 | 8 | 8 |
| 2 | 3 | 2 | 6 |
| **Mean** | **2** | **5** | **7** |

The time-weighted covariance enters the exact expression for mean mass flux.

$$
\overline{QC}=\overline{Q}\,\overline{C}+\operatorname{Cov}(Q,C)
$$

| Calculation | Mean mass flux |
| :--- | ---: |
| Product of means | 10 g/s |
| Mean of paired interval fluxes | **7 g/s** |
| Covariance correction | −3 g/s |

The result from aligned observations is 7 g/s. The product of means overestimates the flux by approximately 43% in this example. Additional information is needed if the alignment of the original observations is unknown.

This numerical example was checked with the bundled [`load_transform`](skills/sre/scripts/sre.py) function. It illustrates the kinds of problems SRE addresses. It is not a comparative evaluation of LLM performance.

<details>
<summary>Reproduce the calculation with Python</summary>

Run the following from the repository root.

```python
from skills.sre.scripts.sre import load_transform

result = load_transform(
    flow=[1, 3],
    concentration=[8, 2],
    paired=True,
)

print(result["mean_g_s"])              # 7.0
print(result["product_of_means_g_s"])  # 10.0
print(result["covariance_g_s"])       # -3.0
```

</details>

### Potential applications

| Domain | Example tasks |
| :--- | :--- |
| Analytical chemistry and environmental monitoring | Troubleshooting blank measurements, mass balances, method validation |
| Life sciences and bioinformatics | Omics interpretation, competing biological mechanisms, confounding |
| Physics and engineering | Model assumptions, physical design principles, limiting cases |
| Exploring scientific ideas | Hypothesis generation, experiment ideas, overlooked questions |

## Getting started

### ChatGPT

1. Open the plugin management screen in your workspace.
2. If GitHub import is available, select this repository.
3. Select SRE and enter a scientific question.

```text
https://github.com/Respice001/scientific-reasoning-engine
```

Import availability depends on host features, workspace configuration and permissions. Installation in ChatGPT Business remains to be verified. The supplied skill instructions are primarily in Japanese and specify Japanese responses by default.

**Example prompts**

```text
Use SRE to challenge this hypothesis.
Propose competing mechanisms and a minimal experiment to distinguish them.
```

```text
Use SRE to audit this mathematical model.
Check units, assumptions, boundary conditions and conditions that reverse the conclusion.
```

```text
Use SRE to reframe this question and explore alternative hypotheses.
```

### Python utilities

Python 3.10 or later. These commands use the Python standard library and require no external model API.

```bash
git clone https://github.com/Respice001/scientific-reasoning-engine.git
cd scientific-reasoning-engine

python skills/sre/scripts/sre.py guide
python skills/sre/scripts/sre.py plan "Quantitative analysis of river COD load" Quantitative
```

<details>
<summary>Repository structure</summary>

```text
scientific-reasoning-engine/
├── .codex-plugin/plugin.json        # Plugin manifest
├── plugin.json                     # Plugin manifest
├── assets/sre.png                  # Logo
├── skills/
│   ├── sre/                        # Main coordination skill
│   │   ├── SKILL.md
│   │   ├── state.schema.json       # Session-state schema
│   │   ├── references/instant.md   # Paired trial protocol
│   │   └── scripts/
│   │       ├── sre.py              # Routing, calculations and state validation
│   │       ├── benchmark.py        # Trial planning, blinding and scoring
│   │       ├── trial.py            # Protocol and results consistency checks
│   │       └── visual.py           # SVG diagrams
│   └── sre-*/                      # 19 specialized skills
├── README.md
└── README.en.md
```

</details>

## Evaluation

The plugin includes utilities for comparing answers with and without SRE. If used, comparisons should keep the model, materials, tools and usage conditions consistent.

| Dimension | Metrics |
| :--- | :--- |
| Accuracy | Pass rate, major errors, excessive withholding of conclusions |
| Gains and regressions | Rescue rate and damage rate |
| Originality | Promising independent ideas assessed against a predefined rubric |
| Resource use | Response time, tool calls, answer length and failure rate |

The offline [benchmark](skills/sre/scripts/benchmark.py) and [trial](skills/sre/scripts/trial.py) utilities support protocol locking, removal of condition labels for grading, and paired descriptive statistics. See the [trial procedure](skills/sre/references/instant.md) (Japanese). They do not automatically call an LLM to decide scientific truth.

> [!IMPORTANT]
> This is a personal prototype. It does not guarantee better answers or zero usage of quotas. SRE cannot control ChatGPT’s model selection, quotas or billing. Check the accuracy of its answers as needed.

## Ideas for future improvements

- [ ] Fix issues and unnecessary steps encountered in everyday use
- [ ] Compare answer quality and response time with Instant
- [ ] Check installation in ChatGPT Business
- [ ] Improve session handoff and diagrams

## Project information

A personal hobby project built for practical everyday use.

- Idea, usage, improvement requests and maintenance — [Respice001](https://github.com/Respice001)
- Design, implementation and development — delegated to LLMs
- Implementation — Markdown skills / JSON / Python
- Included version — 0.15.1
- License — not specified

---

<div align="center">

**Scientific Reasoning Engine**

*Question precisely. Explore broadly. Verify critically.*

</div>
