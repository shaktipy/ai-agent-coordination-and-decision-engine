# System Architecture & Agent Workflow Guide

## Overview
The Nexus Enterprise Workflow Platform is a multi-agent AI-powered code review system. It uses a central Master Orchestrator that routes code to specialised review agents, whose findings are merged by an Aggregator into a final scored report.

## System Architecture

```
Web Dashboard (HTML/JS)
    |
    | POST /api/review | /api/github-review | /api/review/upload
    v
FastAPI Server (api/server.py)
    |
    v
Master Orchestrator (agents/orchestrator.py)
    |-- Keyword heuristic classification
    |-- LLM-based fallback classification (Groq)
    |-- Routes to: SECURITY / PERFORMANCE / QUALITY / DOCS / FULL
    |
    +--- SecurityAgent (agents/reviewers/security_agent.py)
    |         |-- BanditScanTool
    |         |-- SecretPatternTool
    |         |-- UnsafeFunctionTool
    |
    +--- PerformanceAgent (agents/reviewers/performance_agent.py)
    |         |-- RadonComplexityTool (Cyclomatic CC)
    |         |-- RadonMITool (Maintainability Index)
    |         |-- NestedLoopTool
    |
    +--- QualityAgent (agents/reviewers/quality_agent.py)
    |         |-- PylintScanTool
    |         |-- NamingConventionTool
    |
    +--- DocsTestAgent (agents/reviewers/docs_test_agent.py)
              |-- DocstringCoverageTool
              |-- TestPresenceTool
    |
    v
Aggregator (agents/aggregator.py)
    |-- Merges all agent reports
    |-- Computes Overall Score (0-100)
    |-- Generates Executive Summary via LLM
    |
    v
FinalReviewReport (models/schemas.py)
    |-- JSON response to frontend
    |-- OR PDF via ReportRenderer (agents/report_renderer.py)
```

## How Routing Works (Master Orchestrator)

1. **Keyword Heuristic (fast)**: If query contains words like "security", "vulnerability", "sql" → routes to SecurityAgent only.
2. **Performance keywords**: "slow", "complexity", "loop", "optimize" → PerformanceAgent.
3. **Quality keywords**: "pylint", "naming", "clean code" → QualityAgent.
4. **Docs keywords**: "docstring", "test", "documentation" → DocsTestAgent.
5. **Full Analysis**: When query is generic or says "full review" → runs ALL 4 agents.
6. **LLM Fallback**: If heuristics are inconclusive, LLM classifies the intent using Groq.

## Score Computation

Overall score starts at 100 and gets deducted based on findings:
| Severity | Deduction |
|---|---|
| CRITICAL | -15 points |
| HIGH | -8 points |
| MEDIUM | -4 points |
| LOW | -1 point |

Final score is clamped between 0 and 100.

## GitHub Integration Flow
1. User enters GitHub repo URL in the `🐙 GitHub` tab.
2. Frontend calls `POST /api/github-repo-files` with the URL.
3. Backend fetches the file tree via GitHub Git Trees API (`?recursive=1`).
4. Only code files (`.py`, `.js`, `.ts`, `.java`, etc.) are listed.
5. User selects a file; its path is stored.
6. On "Run Analysis", frontend calls `POST /api/github-review` with repo URL + file path.
7. Backend fetches raw file content from `raw.githubusercontent.com`.
8. Code is passed through the full agent pipeline.

## Remediation Engine Flow
1. After review, user selects categories (Security / Quality / Performance / Docs).
2. Frontend calls `POST /api/github-remediate` with code + findings + categories.
3. RemediationAgent filters only the relevant findings.
4. LLM (Groq) generates the fixed code, preserving formatting.
5. Frontend renders a split-screen diff viewer showing original vs fixed code.

## FAQs

- **Q: What model does Nexus use for LLM tasks?**
  - A: Groq API with configurable model via `GROQ_MODEL` in `.env`. Default: `openai/gpt-oss-120b`.
- **Q: How does Nexus handle multiple languages?**
  - A: Python gets deep AST analysis. Other languages (JS, Java, Go, etc.) get regex-based heuristic analysis via `lang_detector.py`.
- **Q: Where is review history stored?**
  - A: In Supabase (if configured) or in local API fallback memory. Retrievable via `GET /api/history`.
- **Q: Can I review a private GitHub repository?**
  - A: No. Currently only public repositories are supported via the GitHub Raw Content API.
