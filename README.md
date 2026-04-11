# Personal AI Organism

[中文](README_ZH.md) | English

> Design your AI assistant as a living organism — not a tool, but a symbiotic partner.

[![License: CC BY-SA 4.0](https://img.shields.io/badge/License-CC%20BY--SA%204.0-lightgrey.svg)](https://creativecommons.org/licenses/by-sa/4.0/)

---

## What Is This

This is a conceptual architecture for designing a **Personal AI Organism**, inspired by biology:

- An organism is not a pile of features — it's a set of **collaborating systems**
- Each system has a clear responsibility and a well-defined interface
- The whole emerges as more intelligent than the sum of its parts

Using this framework, I evolved my personal AI assistant from "a chatbot" into "a continuously growing AI companion."

---

## Six Biological Systems

| System | Biological Analogy | Core Responsibility |
|--------|--------------------|---------------------|
| 🦴 Skeleton | Skeleton | Rules, Skill ecosystem, project portfolio — defines the organism's shape |
| 🧠 Neural | Brain | Memory layer, Wiki knowledge base, association graph — storage & retrieval |
| 🛡️ Immune | Immune | Red lines, security gates, zero-fabrication rules — resists degradation |
| 🔄 Metabolism | Metabolism | Assimilation, compression test, degradation — knowledge lifecycle |
| 📡 Sensory | Sensory | Email nerve, messaging perception, signal bus — senses the external world |
| ⚙️ Autonomic | Autonomic Nervous | Hippocampus consolidation, evolution engine, cron jobs — runs itself |

---

## Architecture Diagrams

### Static: Six Systems Overview

![AI Organism Architecture](diagrams/01_architecture_en.png)

### Dynamic: One Day's Data Flow

![AI Organism Daily Flow](diagrams/02_flow_en.png)

---

## Core Design Principles

**1. The biological metaphor is a constraint, not decoration**

Every system must answer: "What are your metabolic byproducts? What is your self-healing mechanism?" — this forces a more complete design.

**2. Perception and execution are separate**

The Sensory system only collects signals — it never judges. The Immune system only filters — it never stores. Clear responsibilities enable independent evolution.

**3. The Autonomic system is the core moat**

A system that runs while you sleep is a true organism. Daytime interactions are the conscious mind; nightly consolidation is the subconscious.

**4. Metabolism = the life and death of knowledge**

Don't just store knowledge — let it go through the full lifecycle: assimilation → compression test → degradation. Without this, memory only grows and never shrinks.

**5. Immunity before intelligence**

No matter how smart the system, without red-line constraints and zero-fabrication rules, it will produce hallucinated outputs when unsupervised. The Immune system is infrastructure, not optional.

---

## Further Reading

Want to see what this architecture looks like in practice? Read the original article (Chinese):

**[2 AM: My AI System Started Dreaming on Its Own](https://mp.weixin.qq.com/s/Q6Nii5aFTBAPibpzfWVRdQ)**

---

## Related Work

This project was developed independently. After publishing, we discovered several projects exploring overlapping ideas from different angles — a sign the space is maturing:

| Project | Stars | What they focus on |
|---------|-------|--------------------|
| [ldclabs/anda-hippocampus](https://github.com/ldclabs/anda-hippocampus) | 41 | Deep hippocampus memory graph in Rust; 3-phase sleep consolidation (NREM/REM/Pre-Wake) |
| [kitfunso/hippo-memory](https://github.com/kitfunso/hippo-memory) | 457 | Memory half-life decay + `hippo sleep` consolidation; "good memory is knowing what to forget" |
| [Narco995/nexusforge-ai-organism](https://github.com/Narco995/nexusforge-ai-organism) | — | Explicit "Living Organism Architecture" naming; 4-organ model with event bus |

**Key difference**: those projects each implement one organ. `ai-organism` is the only framework that unifies all six systems — Skeleton, Neural, Immune, Metabolism, Sensory, and Autonomic — into a single deployable architecture with real-world evidence.

---

## Discussion

This framework is a personal practice summary — there are no definitive answers.

Open an Issue to discuss:
- How would you design your own Metabolism system?
- Where should the Immune system's red lines live, and who maintains them?
- How do you implement the Autonomic system on different AI platforms?

---

## License

[CC-BY-SA 4.0](LICENSE) · TerryFYL · 2026
