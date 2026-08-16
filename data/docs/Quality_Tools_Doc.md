# Code Quality & PEP8 Compliance Tools Documentation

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
