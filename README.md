# 🚀 Development of Enterprise Workflow Platform with Decision Automation System

> **Infosys Springboard Virtual Internship 7.0**
> Built with **LangChain · Groq (Llama 3) · FastAPI · ReportLab**

---

## 🔍 Overview

A fully automated enterprise workflow platform. A central **Master Orchestrator (Decision Automation System)** analyses the user's request, decides which review dimension is needed, and dispatches to a team of specialised reviewer agents. All findings are merged by an **Aggregator** into a structured health-scored report, exportable as a **PDF** or browsable in a **Web Dashboard** with full Dark / Light theme support.

### ✅ Key Features

- **🌙 Dark / Light Theme Toggle**: Full space-themed dark mode with star-field background, floating planet, and proper CSS variable isolation.
- **🌐 Multi-Language Code Analysis**: Deep syntax/AST support for Python, plus regex-powered heuristic analysis for JavaScript, TypeScript, Java, C++, Go, Rust, C#, PHP, and Ruby.
- **🔍 Live Auto-Detect (Paste Mode)**: Automatically identifies the language of pasted code and adjusts CodeMirror syntax highlighting dynamically.
- **📊 Dynamic Analysis Graph**: Interactive Chart.js visualization mapping agent review scores and issue severity, with an expandable full-screen modal. Includes a toggleable **Radar Chart** for Full Code Analysis to visualize multi-dimensional agent performance.
- **🤖 Nexus Bot (RAG Assistant)**: AI Assistant with pulsing trigger button, TF-IDF / Gemini-powered documentation RAG, and full dark-mode support.
- **📋 Structured Report Accordion**: Agent-by-agent findings table with severity tags, line references, and fix suggestions.
- **📜 Review History & Memory**: Persistent session memory via Supabase (cloud) or local API fallback.
- **📈 Prometheus Metrics & Grafana Dashboard**: Built-in `/metrics` endpoint with a pre-provisioned Grafana dashboard for live monitoring.
- **🐙 GitHub MCP Real-Time Review**: Fetch and review a **single file** directly from any public GitHub repository in real-time — no cloning or uploading needed.
- **🛠️ AI Code Remediation Engine**: After a review, select issue categories (Security, Quality, Performance, Docs) and let the AI apply targeted fixes. A built-in diff viewer shows the patched code.

---

## 📸 Screenshots

### ☀️ Light Mode — Dashboard & Code Editor
![Dashboard Light Mode](assets/dashboard-light-mode.png)

### 🐙 GitHub MCP — Real-Time Repository Review
![GitHub MCP Review](assets/github-mcp-review.png)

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
| **GitHub MCP** ⭐ | Fetches a single file from any public GitHub repo — enforces single-file review scope |
| **MemoryManager** | Manages short-term context and long-term memory for persistent AI awareness |
| **ReportRenderer** | Builds styled multi-section PDF from FinalReviewReport via reportlab |
| **Nexus Bot (RAG Assistant)** | AI Assistant with TF-IDF / Gemini powered documentation RAG |
| **FastAPI Server** | Serves REST API (`/api/review`, `/api/github-review`, `/api/github-remediate`, `/api/nexus/chat`) and web dashboard |
| **Prometheus Metrics** | `/metrics` endpoint exposing total reviews, recurring issues, learned rules |
| **Grafana Dashboard** | Pre-provisioned Nexus dashboard via `grafana/provisioning/` |

---

## 🔧 Tech Stack

| Layer | Technology |
|---|---|
| Agent / LLM | LangChain, OpenRouter (`openai/gpt-oss-120b`), Google Gemini AI |
| RAG Engine | TF-IDF term frequency search, Markdown/PDF document parser, chunking pipeline |
| Static Analysis | bandit, radon, pylint, AST (stdlib) |
| Data Contracts | Pydantic v2 |
| Web API | FastAPI, Uvicorn, Python-Multipart |
| PDF Export | ReportLab |
| Dashboard & Bot UI | HTML5, CSS3 (glassmorphism, dark/light themes), JavaScript (Chart.js, CodeMirror) |
| GitHub Integration | GitHub Raw Content API (MCP-style single-file fetching) |
| Code Remediation | LLM-powered category-aware fix engine with diff viewer |
| Monitoring | Prometheus, Grafana, Docker Compose |
| Auth & Storage | Supabase (PostgreSQL + Auth) |
| Tests | pytest |

---

## 🐙 GitHub MCP Review & 🛠️ Code Remediation (New)

### GitHub MCP — Single File Review
1. Click the **🐙 GitHub MCP** tab in the left panel
2. Enter a public **Repository URL** (e.g. `https://github.com/user/repo`)
3. Enter the **File Path** of a single file (e.g. `src/main.py`)
4. Optionally add instructions in the query box (e.g. `run security analysis only`)
5. Click **Initiate Enterprise Workflow Analysis**

> ⚠️ Only **single-file** reviews are supported. The engine fetches exactly the file you specify.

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

## ⚙️ Setup & Usage

### 1 — Install dependencies
```bash
pip install -r requirements.txt
```

### 2 — Configure environment
Create `.env` in the project root:
```env
GROQ_API_KEY=your_groq_api_key_here
GEMINI_API_KEY=your_gemini_api_key_here
```

> Optional: Configure `web/config.js` with your Supabase URL and anon key for persistent review history and auth.

### 3 — Start the Application

**Option A - Local (no Docker)**
```bash
python main.py
```
Open **http://localhost:8000** in your browser.

**Option B - Docker Compose (with Prometheus + Grafana monitoring)**
```bash
docker-compose up --build
```
| Service | URL |
|---|---|
| Nexus API + Dashboard | http://localhost:8000 |
| Prometheus | http://localhost:9090 |
| Grafana | http://localhost:3000 |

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

```
ai-agent-coordination-engine/
+-- agents/
�   �   +-- bandit_scan_tool.py
�   �   +-- secret_pattern_tool.py
�   �   +-- unsafe_function_tool.py
�   �   +-- radon_complexity_tool.py
�   �   +-- nested_loop_tool.py
�   �   +-- pylint_scan_tool.py
�   �   +-- naming_convention_tool.py
�   �   +-- docstring_coverage_tool.py
�   �   +-- test_presence_tool.py
�   �   +-- file_manager_tool.py
�   +-- utils/
�   �   +-- llm_factory.py
�   �   +-- memory_manager.py
�   �   +-- lang_detector.py       <- Multi-language heuristic detection
�   +-- orchestrator.py
�   +-- aggregator.py
�   +-- report_renderer.py
+-- api/
�   +-- server.py
�   +-- rag_engine.py              <- Nexus Bot RAG retrieval engine
+-- data/
�   +-- docs/                      <- Tool documentation (PDFs & MD)
+-- scripts/
�   +-- generate_docs.py           <- Documentation builder script
+-- benchmark.py
+-- docker-compose.yml
+-- long_term_memory.json
+-- prometheus/
?   +-- prometheus.yml              <- Prometheus scrape config
+-- grafana/
?   +-- provisioning/
?       +-- dashboards/
?           +-- nexus_dashboard.json <- Pre-built Grafana dashboard
+-- models/
�   +-- schemas.py
+-- rag_documents_structure.txt    <- RAG documentation structure guide
+-- tests/
�   +-- test_tools.py
�   +-- test_orchestrator.py
�   +-- test_performance.py
�   +-- test_multilang.py          <- Multi-language regex & detection tests
+-- web/
�   +-- index.html
�   +-- style.css                  <- Dual-theme CSS (light + space dark mode)
�   +-- app.js
�   +-- config.js
+-- main.py
+-- requirements.txt
+-- .env
+-- README.md
```

---

## ?? License

This project is licensed under the MIT License. See the [LICENSE](LICENSE) file for details.

## ?? Author

**SHAKTI VARDHAN SINGH**
Infosys Springboard Virtual Internship 7.0
Enterprise Workflow Platform | Python Full-Stack Track
