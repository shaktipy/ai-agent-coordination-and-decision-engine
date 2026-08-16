# Security Audit Tools & Security Agent Documentation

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
