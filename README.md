# 🚀 Development of Enterprise Workflow Platform with Decision Automation System

> **Infosys Springboard Virtual Internship 7.0**
> Built with **LangChain · Groq (Llama 3) · FastAPI · ReportLab**

---

## 🔍 Overview

A fully automated enterprise workflow platform. A central **Master Orchestrator (Decision Automation System)** analyses the user's request, decides which review dimension is needed, and dispatches to a team of specialised reviewer agents. All findings are merged by an **Aggregator** into a structured health-scored report, exportable as a **PDF** or browsable in a **Web Dashboard** with full Dark / Light theme support.

### ✅ Key Features

- **🌙 Dark / Light Theme Toggle**: Full space-themed dark mode with star-field background, floating planet, and proper CSS variable isolation.
- **🌐 Multi-Language Code Analysis**: Deep syntax/AST support for Python, plus regex-powered heuristic analysis for JavaScript, TypeScript, Java, C++, Go, Rust, C#, PHP, and Ruby.
- **🛡️ Admin Dashboard & Global Rules**: Dedicated admin panel for system-wide metrics, live session tracking, and a **Global Rules Engine** (force-inject custom instructions across all user reviews).
- **📊 Dynamic Analysis Graph**: Interactive Chart.js visualization mapping agent review scores and issue severity, with an expandable full-screen modal. Includes a toggleable **Radar Chart** for Full Code Analysis to visualize multi-dimensional agent performance.
- **🤖 Nexus Bot (RAG Assistant)**: AI Assistant with pulsing trigger button, TF-IDF + Groq-powered documentation RAG, and full dark-mode support.
- **📋 Structured Report Accordion**: Agent-by-agent findings table with severity tags, line references, and fix suggestions.
- **📜 Detailed Review History & Session Isolation**: Secure session handling via Supabase auth. 1-click restoring of full past review sessions (including code and results) and custom UI modals for rule deletion.
- **🐙 GitHub File Review**: Automatically fetches a repository's file tree directly from public GitHub repositories for easy point-and-click single-file selection and real-time review.
- **🛠️ AI Code Remediation Engine**: After a review, select issue categories (Security, Quality, Performance, Docs) and let the AI apply targeted fixes. A built-in diff viewer shows the patched code.

---

## 📸 Screenshots

### ☀️ Light Mode — Dashboard & Code Editor
![Dashboard Light Mode](assets/dashboard-light-mode.png)

### 🐙 GitHub — Real-Time Repository Review
![GitHub Review](assets/github-api-review.png)

### 🌙 Dark Mode — Dashboard with Nexus Bot RAG Assistant
![Dark Mode with Nexus Bot](assets/dashboard-dark-mode-nexusbot.png)

---

## 🏗️ System Architecture

```
            +-------------------------+
            |      Web Dashboard       |
            |  paste / upload / GitHub |
            |  Dark / Light Theme UI   |
            +-------------------------+
                         |  POST /api/review | /api/github-review
                         v
         +-------------------------------+
         |     Master Orchestrator        |
         |  · Keyword + LLM routing       |
         |  · Selects agent focus         |
         +-------------------------------+
                    |
       +------------+----------------------------+
       v            v            v               v
 +----------+ +----------+ +----------+ +-------------+
 | Security | |  Perf &  | | Quality  | |  Docs &      |
 |  Agent   | | Complexity| |  Agent   | |  Tests Agent |
 +----------+ +----------+ +----------+ +--------------+
      |            |            |              |
      +----------------------------------------+
                         |
             +-----------------------+
             |      Aggregator        |
             |  · Merge findings      |
             |  · Score 0-100         |
             |  · Executive summary   |
             +-----------------------+
                         |
             +-----------------------+       POST /api/github-remediate
             |   Remediation Agent    | <-----------------------------+
             |  · Category filtering  |                               |
             |  · LLM-powered fixes   |                               |
             |  · Diff output         |                    [User selects categories]
             +-----------------------+
```

---

## 🤖 Agents & Components

| Component | Role |
|---|---|
| **MasterOrchestrator** | Routes by keyword heuristic or LLM classification to SECURITY / PERFORMANCE / QUALITY / DOCS / FULL |
| **SecurityAgent** | Integrates bandit, regex secret scanner, and AST unsafe-function detector |
| **PerformanceAgent** | Uses radon cc (cyclomatic complexity), radon mi (maintainability index), and nested-loop depth |
| **QualityAgent** | Runs pylint and PEP 8 naming convention AST checker |
| **DocsTestAgent** | Checks public docstring coverage and unit-test file presence |
| **Aggregator** | Merges findings, computes health score (critical: -15, high: -8, medium: -4, low: -1) |
| **RemediationAgent** ⭐ | Takes findings + selected categories and uses LLM to generate targeted code fixes |
| **GitHub Integration** ⭐ | Fetches a file tree from any public GitHub repo — enforces point-and-click single-file review scope |
| **MemoryManager** | Short-term context via **LangGraph `MemorySaver` checkpointer**; long-term history & rules via **Supabase** (with SQLite fallback) |
| **ReportRenderer** | Builds styled multi-section PDF from FinalReviewReport via reportlab |
| **Nexus Bot (RAG Assistant)** | AI Assistant with TF-IDF + Groq-powered documentation RAG and **input/retrieval/output guardrails** |
| **Auth & Security (`api/auth.py`)** | Supabase Bearer JWT verification (`/api/auth/*`) protecting user and admin endpoints |
| **FastAPI Server** | Serves REST API (`/api/auth/*`, `/api/review`, `/api/github-review`, `/api/github-repo-files`, `/api/github-remediate`, `/api/nexus/chat`, `/api/admin/*`) and web dashboard |

---

## 🔧 Tech Stack

| Layer | Technology |
|---|---|
| Agent / LLM | LangChain, LangGraph (`StateGraph` + `MemorySaver`), Groq |
| RAG Engine | TF-IDF search, Markdown/PDF parser, prompt-injection & secret-redaction guardrails |
| Static Analysis | bandit, radon, pylint, AST (stdlib) |
| Data Contracts | Pydantic v2 |
| Web API | FastAPI, Uvicorn, Python-Multipart |
| PDF Export | ReportLab |
| Dashboard & Bot UI | HTML5, CSS3 (glassmorphism, dark/light themes), JavaScript (Chart.js, CodeMirror) |
| GitHub Integration | GitHub REST & Raw Content API (repository tree & single-file fetching) |
| Code Remediation | LLM-powered category-aware fix engine with diff viewer |
| Auth & Storage | Supabase (Auth JWT + PostgreSQL) with local SQLite fallback |
| Tests | pytest |

---

## 🐙 GitHub Review & 🛠️ Code Remediation (New)

### GitHub — Auto File-Fetch Review
1. Click the **🐙 GitHub** tab in the left panel
2. Enter a public **Repository URL** (e.g. `https://github.com/shaktipy/ai-agent-coordination-and-decision-engine`)
3. The system will automatically fetch the entire file tree. Select a file from the list.
4. Optionally add instructions in the query box (e.g. `run security analysis only`)
5. Click **Initiate Enterprise Workflow Analysis**

> ⚠️ Only **single-file** reviews are supported. The engine fetches exactly the file you specify from the GitHub tree API.

### Code Remediation — AI-Powered Fixes
After any review (paste, upload, or GitHub), a **Code Remediation** panel appears:
1. Select categories to fix: **Security**, **Quality**, **Performance**, **Docs**
2. Click **Generate Fixes**
3. The AI applies targeted fixes for only those categories
4. The patched code appears in the **Split-Screen Diff Viewer** below
   - **Green** highlighted lines indicate newly added code.
   - **Red** highlighted lines indicate removed code.
   - Both panels scroll synchronously.
   - One-click **📋 Copy** buttons are available to easily extract the original or fixed code.

> 💡 If no findings exist for a selected category, an inline error message is shown on screen.

---

## 🛡️ Admin Dashboard & Global Rules

The platform includes a dedicated, secure **Admin Dashboard** for system administrators to monitor usage and enforce organization-wide code standards.

1. **Secure Access**: Configured administrators see a special `🛡️ Admin Panel` button upon login.
2. **Global Metrics**: View the total number of reviews processed across the enterprise, the number of active users, and system health.
3. **Global Rules Engine**: Admins can enforce custom rules (e.g., *"All Python code MUST have type hints"*). These rules are **injected into every user's session context automatically**, ensuring all AI agents review code against company policy.
4. **Active Sessions Monitoring**: Track which users are running reviews and monitor the most common recurring technical debt issues across the organization in real-time.

---

## 📜 Detailed Review History & Session Isolation

The platform ensures that user data is securely isolated via **Supabase Authentication**. 

- **Session Isolation**: Each user gets a completely fresh dashboard. Findings, recurring issues, and learned rules do not leak between accounts.
- **1-Click Past Sessions**: The History pane displays a timeline of **Past Review Sessions**. Each card shows the health score, finding count, filename, and a brief summary.
- **Full Context Restoration**: Clicking a past session instantly reloads the entire state—the original code is restored in the editor, and the detailed multi-agent report is re-rendered in the results pane.
- **Custom Learnings**: Users can type `"remember to always..."` in the query box to save personal AI guidelines. A custom UI modal allows users to safely delete these rules or past sessions when no longer needed.

---

## ⚙️ Setup & Usage

### 1 — Install dependencies
```bash
pip install -r requirements.txt
```

### 2 — Configure environment
Create `.env` in the project root:
```env
GROQ_API_KEY=your_groq_api_key_here
GROQ_MODEL=openai/gpt-oss-120b
```

> Optional: Configure `web/config.js` with your Supabase URL and anon key for persistent review history and auth.

### 3 — Start the Application

**Option A - Local (no Docker)**
```bash
python main.py
```
Open **http://localhost:8000** in your browser.

**Option B - Docker Compose**
```bash
docker-compose up --build
```
| Service | URL |
|---|---|
| Nexus API + Dashboard | http://localhost:8000 |

### 4 — Run tests
```bash
python -m pytest tests/ -v
```

---

## 🎨 UI Themes

| Mode | Description |
|---|---|
| ☀️ **Light Mode** | Clean white design with orange accents and animated gradient mesh background |
| 🌙 **Dark Mode** | Space-themed dark blue with star-field, floating planet, and blue accent palette |

Theme preference is saved in localStorage and restored on next visit.

---

## 📁 Project Structure

`
ai-agent-coordination-engine/
|-- agents/
|   |-- reviewers/
|   |   |-- security_agent.py
|   |   |-- performance_agent.py
|   |   |-- quality_agent.py
|   |   +-- docs_test_agent.py
|   |-- tools/
|   |   |-- bandit_scan_tool.py
|   |   |-- secret_pattern_tool.py
|   |   |-- unsafe_function_tool.py
|   |   |-- radon_complexity_tool.py
|   |   |-- nested_loop_tool.py
|   |   |-- pylint_scan_tool.py
|   |   |-- naming_convention_tool.py
|   |   |-- docstring_coverage_tool.py
|   |   |-- test_presence_tool.py
|   |   +-- file_manager_tool.py
|   |-- utils/
|   |   |-- llm_factory.py
|   |   |-- memory_manager.py      <- LangGraph MemorySaver + Supabase/SQLite
|   |   +-- lang_detector.py       <- Multi-language heuristic detection
|   |-- orchestrator.py            <- LangGraph StateGraph + MemorySaver
|   |-- aggregator.py
|   |-- remediation.py             <- AI code remediation engine
|   +-- report_renderer.py
|-- api/
|   |-- auth.py                    <- Supabase JWT auth & admin verification
|   |-- github_api.py              <- GitHub REST & Raw Content API fetcher
|   |-- rag_engine.py              <- Nexus Bot RAG + guardrails
|   +-- server.py                  <- Protected FastAPI routes & static host
|-- data/
|   +-- docs/                      <- Tool documentation (PDFs & MD)
|-- grafana/
|   +-- provisioning/              <- Grafana datasource & dashboard config
|-- models/
|   +-- schemas.py
|-- prometheus/
|   +-- prometheus.yml
|-- scripts/
|   +-- generate_docs.py           <- Documentation builder script
|-- tests/
|   |-- test_api.py                <- API, auth, guardrail & history tests
|   |-- test_tools.py
|   |-- test_orchestrator.py
|   |-- test_performance.py
|   +-- test_multilang.py          <- Multi-language regex & detection tests
|-- web/
|   |-- index.html
|   |-- style.css                  <- Dual-theme CSS (light + space dark mode)
|   |-- app.js
|   |-- admin.html
|   |-- admin.js
|   +-- config.js
|-- benchmark.py
|-- docker-compose.yml
|-- Dockerfile
|-- main.py
|-- requirements.txt
+-- README.md
`

---

## 📄 License

This project is licensed under the MIT License. See the [LICENSE](LICENSE) file for details.

## 👤 Author

**SHAKTI VARDHAN SINGH**
Infosys Springboard Virtual Internship 7.0
Enterprise Workflow Platform | Python Full-Stack Track
