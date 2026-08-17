# ?? Development of Enterprise Workflow Platform with Decision Automation System

> **Infosys Springboard Virtual Internship 7.0**
> Built with **LangChain � Groq (Llama 3) � FastAPI � ReportLab**

---

## ?? Overview

A fully automated enterprise workflow platform. A central **Master Orchestrator (Decision Automation System)** analyses the user's request, decides which review dimension is needed, and dispatches to a team of specialised reviewer agents. All findings are merged by an **Aggregator** into a structured health-scored report, exportable as a **PDF** or browsable in a **Web Dashboard** with full Dark / Light theme support.

### ? Key Features

- **?? Dark / Light Theme Toggle**: Full space-themed dark mode with star-field background, floating planet, and proper CSS variable isolation. Light mode is preserved exactly as originally designed.
- **?? Multi-Language Code Analysis**: Deep syntax/AST support for Python, plus regex-powered heuristic analysis for JavaScript, TypeScript, Java, C++, Go, Rust, C#, PHP, and Ruby.
- **?? Live Auto-Detect (Paste Mode)**: Automatically identifies the language of pasted code and adjusts CodeMirror syntax highlighting and analysis context dynamically, with a pulsing badge indicator.
- **?? Dynamic Analysis Graph**: Interactive dual-axis Chart.js visualization mapping agent review scores and issue severity, with an expandable full-screen modal.
- **?? Nexus Bot (RAG Assistant)**: AI Assistant with pulsing trigger button, phone-sized sliding modal, TF-IDF / Gemini-powered documentation RAG, and full dark-mode visibility support.
- **?? Structured Report Accordion**: Agent-by-agent findings table with severity tags, line references, and fix suggestions � fully readable in both light and dark modes.
- **?? Review History & Memory**: Persistent session memory via Supabase (cloud) or local API fallback � tracks past reviews, recurring issues, and saved rules.
- **📈 Prometheus Metrics & Grafana Dashboard**: Built-in `/metrics` endpoint (Prometheus exposition format) exposing review counts, recurring issues, and learned rules - with a pre-provisioned Grafana dashboard for live monitoring.

---

## ?? Screenshots

![Dashboard View 1](assets/screenshot1.png)
![Dashboard View 2](assets/screenshot2.png)

---

## ??? System Architecture

```
            +-------------------------+
            �      Web Dashboard       �
            �  (paste code / upload)   �
            �  Dark / Light Theme UI   �
            +-------------------------+
                         �  POST /api/review
                         ?
         +-------------------------------+
         �     Master Orchestrator        �
         �  � Keyword + LLM routing       �
         �  � Selects agent focus         �
         +-------------------------------+
                    �
       +------------+----------------------------+
       ?            ?            ?               ?
 +----------+ +----------+ +----------+ +-------------+
 � Security � �  Perf &  � � Quality  � �  Docs &      �
 �  Agent   � � Complexity� �  Agent   � �  Tests Agent �
 +----------+ +----------+ +----------+ +--------------+
      �            �            �              �
  bandit        radon cc     pylint       docstring
  secrets       radon mi     naming       test-presence
  unsafe-fn     nested-loop  checker      checker
      �            �            �              �
      +----------------------------------------+
                         �
             +-----------------------+
             �      Aggregator        �
             �  � Merge findings      �
             �  � Score 0-100         �
             �  � Executive summary   �
             +-----------------------+
                         �
             +-----------------------+
             �    Report Renderer     �
             �  � HTML web view       �
             �  � PDF export          �
             +-----------------------+
```

---

## ?? Agents & Components

| Component | Role |
|---|---|
| **MasterOrchestrator** | Routes by keyword heuristic or LLM classification to SECURITY / PERFORMANCE / QUALITY / DOCS / FULL |
| **SecurityAgent** | Integrates andit, regex secret scanner, and AST unsafe-function detector |
| **PerformanceAgent** | Uses 
adon cc (cyclomatic complexity), 
adon mi (maintainability index), and AST nested-loop depth |
| **QualityAgent** | Runs pylint and PEP 8 naming convention AST checker |
| **DocsTestAgent** | Checks public docstring coverage and unit-test file presence |
| **Aggregator** | Merges findings, computes health score (critical: -15, high: -8, medium: -4, low: -1), writes executive summary |
| **MemoryManager** | Manages short-term context and long-term memory (recurring issues, learnings) for persistent AI awareness |
| **ReportRenderer** | Builds styled multi-section PDF from FinalReviewReport via 
eportlab |
| **Nexus Bot (RAG Assistant)** | AI Assistant with pulsing trigger, phone-sized modal UI, full dark-mode support, and TF-IDF / Gemini powered documentation RAG |
| **RAG Engine (
ag_engine.py)** | Document ingestion, chunking, and contextual answer retrieval from PDF/MD tool docs - strips numeric section prefixes from responses |
| **Lang Detector (lang_detector.py)** | Heuristic + regex language detection for 10+ languages, feeds context into all reviewer agents |
| **FastAPI Server** | Serves REST API (/api/review, /api/nexus/chat, /api/nexus/reload-docs) and web dashboard |
| **Prometheus Metrics** | `/metrics` endpoint in Prometheus exposition format - exposes total reviews, recurring issues, learned rules, and active agents |
| **Grafana Dashboard** | Pre-provisioned Nexus dashboard via `grafana/provisioning/` - visualizes live review metrics from Prometheus |
| **Prometheus Metrics** | `/metrics` endpoint in Prometheus exposition format - exposes total reviews, recurring issues, learned rules, and active agents |
| **Grafana Dashboard** | Pre-provisioned Nexus dashboard via `grafana/provisioning/` - visualizes live review metrics from Prometheus |

---

## ?? Tech Stack

| Layer | Technology |
|---|---|
| Agent / LLM | LangChain, OpenRouter (`openai/gpt-oss-120b`), Google Gemini AI |
| RAG Engine | TF-IDF term frequency search, Markdown/PDF document parser, chunking pipeline |
| Static Analysis | bandit, radon, pylint, AST (stdlib) |
| Data Contracts | Pydantic v2 |
| Web API | FastAPI, Uvicorn, Python-Multipart |
| PDF Export | ReportLab |
| Dashboard & Bot UI | HTML5, CSS3 (animations, glassmorphism, dark/light themes), JavaScript (Chart.js, CodeMirror, Nexus Bot) |
| Monitoring | Prometheus (metrics scraping), Grafana (dashboard visualization), Docker Compose orchestration |
| Monitoring | Prometheus (metrics scraping), Grafana (dashboard visualization), Docker Compose orchestration |
| Auth & Storage | Supabase (PostgreSQL + Auth) |
| Tests | pytest |

---

## ?? Setup & Usage

### 1 � Install dependencies
```bash
pip install -r requirements.txt
```

### 2 � Configure environment
Create .env in the project root:
```env
GROQ_API_KEY=your_groq_api_key_here
GEMINI_API_KEY=your_gemini_api_key_here
```

> Optional: Configure web/config.js with your Supabase URL and anon key for persistent review history and auth.

### 3 � Start the Application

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

### 4 � Run tests
```bash
python -m pytest tests/ -v
```

---

## ?? UI Themes

The dashboard supports a **Dark / Light mode toggle** (top-right corner of the header):

| Mode | Description |
|---|---|
| ?? **Light Mode** | Original clean white design with orange accents and animated gradient mesh background |
| ?? **Dark Mode** | Space-themed dark blue (#000428 to #004e92) with star-field, floating planet, and blue accent palette |

Theme preference is saved in localStorage and restored on next visit.

---

## ?? Project Structure

```
ai-agent-coordination-engine/
+-- .dockerignore
+-- DEPLOYMENT.md
+-- Dockerfile
+-- assets/
�   +-- screenshot1.png
�   +-- screenshot2.png
+-- agents/
�   +-- reviewers/
�   �   +-- security_agent.py
�   �   +-- performance_agent.py
�   �   +-- quality_agent.py
�   �   +-- docs_test_agent.py
�   +-- tools/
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
