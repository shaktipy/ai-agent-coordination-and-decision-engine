# Documentation, Testing & Multi-Agent Orchestrator Engine

## Overview
This module governs documentation coverage, unit testing presence, parallel agent orchestration, score aggregation, and report rendering.

## 1. Docstring Coverage Calculator (`docstring_coverage_tool.py`)
- **Purpose**: Calculates the docstring coverage percentage across functions, classes, and modules.
- **Inputs**: `code` (string).
- **Outputs**: Docstring percentage (0-100%), list of missing docstrings with line numbers.

## 2. Test File Presence Checker (`test_presence_tool.py`)
- **Purpose**: Checks whether unit tests (`test_*.py` or `*_test.py`) exist for the provided source file.
- **Inputs**: Source filename, workspace directory.
- **Outputs**: Test file presence status, test function count, coverage indicator.

## 3. Documentation & Test Agent (`docs_test_agent.py`)
- **Purpose**: Assesses documentation grade and unit test readiness score (0 to 100).

## 4. Master Orchestrator (`orchestrator.py`)
- **Purpose**: LangGraph-powered master engine coordinating parallel execution of Security, Performance, Quality, and Doc/Test Reviewer Agents.

## 5. Aggregator & Decision Automation System (`aggregator.py`)
- **Purpose**: Computes weighted **Final Decision Score**, overall Risk Rating (PASS / REQUIRES REVISION / REJECTED), and executive action items.

## 6. Report Renderer (`report_renderer.py`)
- **Purpose**: Generates downloadable PDF reports with executive summary, score charts, and tool findings breakdown.

## FAQs
- **Q: How is the Final Decision Score calculated?**
  - A: Weighted formula: Security Score (35%) + Performance Score (25%) + Code Quality Score (25%) + Doc/Test Score (15%).
- **Q: What is Nexus Bot?**
  - A: Nexus Bot is your AI Assistant powered by RAG (Retrieval-Augmented Generation) that answers any questions about project tools, parameters, outputs, and usage guidelines.
