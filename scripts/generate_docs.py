import os
import sys

DOCS_DIR = os.path.join(os.path.dirname(os.path.dirname(__file__)), "data", "docs")
os.makedirs(DOCS_DIR, exist_ok=True)

sec_doc = """# Security Audit Tools & Security Agent Documentation

## Overview
The Security Audit Module is designed to perform comprehensive AST-level security scans, secret leak detection, and unsafe Python function pattern matching across project source files.

## 1. Bandit Security Scan Tool (`bandit_scan_tool.py`)
- **Purpose**: Scans Python source code for common security vulnerabilities using static AST parsing.
- **Key Features**:
  - Detects SQL Injections, Hardcoded Passwords, Insecure Imports, `eval()`, `exec()`, `yaml.load()`, and weak cryptographic hashes (MD5, SHA1).
  - Categorizes issues into High, Medium, and Low severity.
- **Inputs**: `code` (string), `filename` (string).
- **Outputs**: Vulnerability details including Line Number, Severity, Issue Code (e.g., B102, B307), Confidence Level, and Remediation guidance.
- **Usage Example**:
  Run via dashboard Security Tab or call `BanditScanTool().run(code, filename)`.

## 2. Secret Pattern & Leak Detector (`secret_pattern_tool.py`)
- **Purpose**: Regex-based scanner for identifying leaked API keys, credentials, private keys, and tokens.
- **Key Features**:
  - Scans for AWS Access Keys, OpenAI Keys (`sk-...`), GitHub Personal Access Tokens, JWTs, Generic Secret Passwords, and RSA Private Keys.
  - Masks detected secrets to prevent accidental log leaks.
- **Inputs**: `code` (string).
- **Outputs**: List of detected secrets, matched patterns, masked preview, and line numbers.

## 3. Unsafe Function Inspector (`unsafe_function_tool.py`)
- **Purpose**: AST inspector that flags high-risk Python built-in function calls.
- **Key Features**:
  - Identifies dangerous calls: `exec()`, `eval()`, `os.system()`, `subprocess.Popen(shell=True)`, `pickle.loads()`, `input()`.
- **Inputs**: Python source code string.
- **Outputs**: Warning list with exact function names, line numbers, and safer alternative recommendations (e.g., use `ast.literal_eval` instead of `eval`).

## 4. Security Reviewer Agent (`security_agent.py`)
- **Purpose**: Multi-agent reviewer coordinating Bandit, Secret Detector, and Unsafe Function tools.
- **Key Features**:
  - Aggregates findings into a Security Score (0 to 100).
  - Assigns Risk Ratings: CRITICAL, HIGH, MEDIUM, LOW, CLEAN.
  - Generates executive security summary and patch recommendations.

## FAQs
- **Q: How is the Security Score calculated?**
  - A: Base score 100 minus weighted penalties: High severity (-20), Medium severity (-10), Secret leaks (-30), Unsafe functions (-15).
- **Q: Can Bandit scan files with syntax errors?**
  - A: If syntax errors exist, Bandit catches AST parse exceptions and reports line syntax issues gracefully.
"""

perf_doc = """# Performance & Complexity Tools Documentation

## Overview
The Performance Module evaluates Python codebase execution efficiency, Cyclomatic Complexity, Maintainability Index, and nested algorithmic loops.

## 1. Radon Complexity Analyzer (`radon_complexity_tool.py`)
- **Purpose**: Analyzes code structure to compute Cyclomatic Complexity (CC) and Maintainability Index (MI).
- **Key Features**:
  - Grades code complexity from Grade A (Simple, low risk) to Grade F (Very complex, extreme risk).
  - Measures Raw Metrics: Lines of Code (LOC), Logical Lines (LLOC), Source Lines (SLOC), and Comment percentage.
- **Inputs**: `code` (string).
- **Outputs**:
  - Cyclomatic Complexity per function/class.
  - Maintainability Index Score (0 to 100).
  - Code Rank (A, B, C, D, E, F).

## 2. Nested Loop & Bottleneck Checker (`nested_loop_tool.py`)
- **Purpose**: AST analyzer detecting deeply nested loop structures that cause algorithmic slowdowns ($O(N^2)$, $O(N^3)$ complexity).
- **Key Features**:
  - Flags loops nested 3+ levels deep (`for` inside `for` inside `while`).
  - Warns about heavy computations inside loops (e.g., API calls, DB queries inside loops).
- **Inputs**: `code` (string).
- **Outputs**: Max nesting depth, offending line numbers, complexity warning.

## 3. Performance Reviewer Agent (`performance_agent.py`)
- **Purpose**: Evaluates overall execution efficiency and memory/CPU bottleneck risks.
- **Key Features**:
  - Calculates Performance Efficiency Score (0 to 100).
  - Offers refactoring suggestions (e.g., vectorization, dictionary lookups over list iteration, list comprehensions).

## FAQs
- **Q: What is a good Maintainability Index?**
  - A: MI > 70 is High Maintainability (Green), 50-69 is Moderate (Yellow), < 50 is Low (Red).
- **Q: How to fix high Cyclomatic Complexity?**
  - A: Break large monolithic functions into smaller helper functions and reduce nested `if/else` conditions.
"""

qual_doc = """# Code Quality & PEP8 Compliance Tools Documentation

## Overview
The Code Quality Module enforces PEP8 styling guidelines, code cleanliness, naming conventions, and flags unused variables or dead code.

## 1. Pylint Static Code Analyzer (`pylint_scan_tool.py`)
- **Purpose**: Runs static code analysis to enforce Python coding standards.
- **Key Features**:
  - Detects unused imports, undefined variables, unreachable code, duplicate code, and syntax violations.
- **Inputs**: Python source code string.
- **Outputs**: Pylint Score (0 to 10), issue category breakdown (Convention, Refactor, Warning, Error).

## 2. Naming Convention & PEP8 Checker (`naming_convention_tool.py`)
- **Purpose**: Enforces standard Python identifier naming styles across functions, classes, and constants.
- **Key Features**:
  - `snake_case` for function and variable names.
  - `PascalCase` for classes.
  - `UPPER_CASE` for global constants.
- **Inputs**: `code` (string).
- **Outputs**: Violations list with non-compliant name, line number, expected pattern, and suggested rename.

## 3. Quality Reviewer Agent (`quality_agent.py`)
- **Purpose**: Aggregates Pylint and Naming Convention results to compute Overall Code Quality Score (0 to 100).

## FAQs
- **Q: What happens if Pylint score is low?**
  - A: The Agent provides automated refactoring tips for clean code standards.
"""

doc_engine_doc = """# Documentation, Testing & Multi-Agent Orchestrator Engine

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
"""

files = {
    "Security_Tools_Doc.md": sec_doc,
    "Performance_Tools_Doc.md": perf_doc,
    "Quality_Tools_Doc.md": qual_doc,
    "Doc_Test_Engine_Doc.md": doc_engine_doc
}

for fname, content in files.items():
    with open(os.path.join(DOCS_DIR, fname), "w", encoding="utf-8") as f:
        f.write(content)
print(f"Markdown documentation generated in {DOCS_DIR}")

# Generate PDFs using ReportLab
try:
    from reportlab.lib.pagesizes import letter
    from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer
    from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle

    styles = getSampleStyleSheet()
    for fname, content in files.items():
        pdf_fname = fname.replace(".md", ".pdf")
        pdf_path = os.path.join(DOCS_DIR, pdf_fname)
        doc = SimpleDocTemplate(pdf_path, pagesize=letter)
        story = []
        lines = content.split("\n")
        for line in lines:
            line_str = line.strip()
            if not line_str:
                story.append(Spacer(1, 6))
            elif line_str.startswith("# "):
                story.append(Paragraph(f"<b><font size=16 color='#FF7B00'>{line_str[2:]}</font></b>", styles['Heading1']))
                story.append(Spacer(1, 8))
            elif line_str.startswith("## "):
                story.append(Paragraph(f"<b><font size=13 color='#10B981'>{line_str[3:]}</font></b>", styles['Heading2']))
                story.append(Spacer(1, 6))
            elif line_str.startswith("### "):
                story.append(Paragraph(f"<b><font size=11 color='#333333'>{line_str[4:]}</font></b>", styles['Heading3']))
                story.append(Spacer(1, 4))
            elif line_str.startswith("- "):
                story.append(Paragraph(f"• {line_str[2:]}", styles['Normal']))
            else:
                # Replace markdown bold **text** with ReportLab bold <b>text</b>
                formatted_line = line_str.replace("**", "<b>", 1)
                while "**" in formatted_line:
                    formatted_line = formatted_line.replace("**", "</b>", 1)
                story.append(Paragraph(formatted_line, styles['Normal']))
        doc.build(story)
        print(f"Generated PDF: {pdf_path}")
except Exception as e:
    print(f"PDF generation note: {e}")
