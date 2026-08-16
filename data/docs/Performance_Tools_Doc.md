# Performance & Complexity Tools Documentation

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
