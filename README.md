# ProofTutor: High School Chemistry Mastery Studio

> **Built for Homingo Hackdays — LLM Apps Track**  
> *Problem Statement: "A tutor for every learner — We want learning apps that prove people actually learned, not apps that only keep them busy."*

**ProofTutor** is a closed-loop AI tutoring studio that refuses to let a student advance on completion metrics alone. Instead of passive chat or watch-time streaks, it models high school chemistry as a **prerequisite Directed Acyclic Graph (DAG)**, diagnoses exact misconceptions in real time, escalates Socratic hints across teaching modalities, and locks progression behind an AI-graded **Proof-of-Learning Gate**.

---

## Core Capabilities

1. **60-Second Micro-Diagnostic (`DIAGNOSTIC`)**
   * Maps the learner's starting baseline across **Stoichiometry & Limiting Reactants** (*Moles & Molar Mass → Balancing Equations → Mole-to-Mole Ratios → Limiting Reactant & Theoretical Yield*).
   * Skips already-mastered prerequisites and drops the learner directly into their first active conceptual gap.

2. **Real-Time Misconception Classifier & 3-Tier Socratic Escalator (`TUTORING`)**
   * Every student response is analyzed via structured JSON schema against a domain-specific misconception taxonomy (e.g., `smaller_mass_is_limiting`, `ignored_subscripts`, `changed_subscripts`).
   * **Strict Socratic Guardrails:** Never dumps the full answer. Escalates support progressively across three tiers:
     * *Tier 1:* Conceptual nudge pointing to the flaw.
     * *Tier 2:* Real-world analogical reframe (e.g., sandwich/recipe ratios).
     * *Tier 3:* Partial worked setup requiring the student to finish the final step.
   * **One-Click Modality Switcher:** *"I'm Still Lost (Switch Analogy)"* cycles between *Everyday Analogy*, *Step-by-Step Math*, and *Visual Particle Model*.

3. **Active Proof-of-Learning Gate (`VERIFICATION`)**
   * Unlocking the next node requires passing a novel transfer problem or Feynman teach-back prompt.
   * A dedicated **Mastery Evaluator** grades submissions on a 3-point rubric (*Conceptual Accuracy*, *Stoichiometric Rigor*, *Transfer Clarity*). Only a score $\ge 2/3$ flips the node to `VERIFIED`.

4. **Multilingual & Level Calibration**
   * Supports **English, Hinglish, Hindi, Bengali, and Tamil**, alongside difficulty calibration (*ELI14 / Intuitive*, *High School Standard*, *AP / JEE Exam-Ready*).

5. **Verifiable Proof-of-Learning Receipt**
   * Exports a standalone **HTML Mastery Receipt** documenting verified prerequisite nodes, specific misconceptions caught and resolved, and hint-escalation telemetry—proving actual comprehension rather than time spent.

---

## System Architecture (LangGraph State Machine)

ProofTutor orchestrates state transitions using **LangGraph** (`StateGraph` + `MemorySaver`) backed by **Google Gemini** structured outputs:

```text
[Student Input / Action]
          │
          ▼
   ┌──────────────┐
   │  route_entry │
   └──────┬───────┘
          ├── action == "switch_modality" ──────────────────► [socratic_tutor] ──► END
          ├── action == "start_gate" ───────────────────────► [generate_verification_gate] ──► END
          ├── phase  == "VERIFICATION" ─────────────────────► [evaluate_proof] ──► END
          └── default ──► [diagnose_misconception]
                                 │
                                 ├── ready_for_gate == True ─► [generate_verification_gate] ──► END
                                 └── needs_practice ─────────► [socratic_tutor] ──► END
```

### Tech Stack
* **Frontend & Hosting:** Streamlit (deployed on Streamlit Community Cloud) with client-side Graphviz DAG rendering.
* **Agent Orchestration:** LangGraph (`StateGraph`, `MemorySaver` checkpointing) & LangChain Core.
* **LLM & Structured Outputs:** Google Gemini API (`gemini-3.5-flash-lite` with `gemini-3.5-flash` fallback) using native Pydantic `json_schema` enforcement.
* **Persistence:** In-memory LangGraph checkpoints + portable JSON session export/resume + downloadable HTML Mastery Receipt.

---

## Repository Structure

```text
prooftutor-chem/
├── .gitignore               # Ignores secrets, virtual environments, and cache files
├── app.py                   # Split-screen Streamlit Mastery Studio UI
├── requirements.txt         # Python dependencies for Streamlit Community Cloud
├── core/
│   ├── __init__.py
│   ├── curriculum.py        # 4-node Chemistry DAG, diagnostic bank & misconception catalog
│   ├── llm_client.py        # Gemini client with model failover & clean text extraction
│   └── state.py             # Pydantic schemas & LangGraph TutorState TypedDict
├── graph/
│   ├── __init__.py
│   └── tutor_graph.py       # LangGraph StateGraph nodes and conditional edges
└── ui/
    ├── __init__.py
    └── components.py        # Graphviz prerequisite DAG & HTML Mastery Receipt builder
```

---

## Local Setup & Running

1. **Clone the repository:**
   ```bash
   git clone https://github.com/<your-username>/prooftutor-chem.git
   cd prooftutor-chem
   ```

2. **Install dependencies:**
   ```bash
   pip install -r requirements.txt
   ```

3. **Set your Gemini API key:**
   Get a free-tier API key from [Google AI Studio](https://aistudio.google.com/).
   * **macOS / Linux:**
     ```bash
     export GEMINI_API_KEY="your-gemini-api-key"
     ```
   * **Windows (PowerShell):**
     ```powershell
     $env:GEMINI_API_KEY="your-gemini-api-key"
     ```

4. **Launch the app:**
   ```bash
   streamlit run app.py
   ```

---

## Deploying to Streamlit Community Cloud

1. Push this repository to GitHub.
2. Go to [share.streamlit.io](https://share.streamlit.io/), click **New app**, select your repository and `main` branch, and set **Main file path** to `app.py`.
3. Open **App settings → Secrets** and add:
   ```toml
   GEMINI_API_KEY = "your-gemini-api-key"
   ```
4. Save and deploy.

---

## Quick Judge Demo Walkthrough (60 Seconds)

1. Open the sidebar and click **Load Struggling Student Demo** to jump directly into an active misconception on **Node 4: Limiting Reactant & Yield** (where a student assumes $4\text{ g}$ of $H_2$ runs out before $32\text{ g}$ of $O_2$ simply because $4 < 32$).
2. Click **I'm Still Lost (Switch Analogy)** to watch the tutor reframe stoichiometry using an everyday sandwich/recipe analogy in the selected language.
3. Reply with the mole-based explanation ($4\text{ g } H_2 = 2\text{ mol}$ and $32\text{ g } O_2 = 1\text{ mol}$, matching the $2:1$ ratio so both finish together) to trigger the **Proof-of-Learning Gate**.
4. Complete the gate verification and click **Download Proof-of-Learning Receipt (HTML)** in the right panel to inspect the verified mastery report.