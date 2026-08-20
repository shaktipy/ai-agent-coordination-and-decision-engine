# Code Quality & Best Practices Guide

## What is Code Quality?
Code quality refers to how clean, readable, maintainable, and bug-free source code is. The Nexus Quality Agent uses Pylint and AST-based naming convention analysis to measure this.

## 1. Naming Conventions (PEP 8)

### Rules Enforced by Nexus Quality Agent
| Element | Convention | Example |
|---|---|---|
| Functions | `snake_case` | `calculate_score()` |
| Variables | `snake_case` | `user_input` |
| Classes | `PascalCase` / `CamelCase` | `SecurityAgent` |
| Constants | `UPPER_SNAKE_CASE` | `MAX_RETRIES = 3` |
| Private methods | `_leading_underscore` | `_tokenize()` |

### Violation Example
```python
# BAD: camelCase for function (violates PEP 8)
def calculateScore():
    pass

# BAD: uppercase variable
UserInput = "test"
```

### Fix
```python
# GOOD: PEP 8 compliant
def calculate_score():
    pass

user_input = "test"
```

---

## 2. Pylint — Code Smell Detection

### What Pylint Checks
- **Unused imports**: Imports that are never referenced.
- **Undefined variables**: Variables used before assignment.
- **Too many branches**: Complex if/elif chains (threshold: 6+).
- **Too many statements**: Functions with 50+ statements.
- **Duplicate code blocks**: Similar logic repeated in multiple places.
- **Missing return statements**: Functions that may not always return a value.

### How Nexus Reports Pylint Issues
Pylint assigns message codes like:
- `C0114` — Missing module docstring
- `W0611` — Unused import
- `R0914` — Too many local variables
- `E1101` — Member has no attribute

---

## 3. Docstring Coverage

### Why Docstrings Matter
Docstrings provide inline documentation that tools, IDEs, and developers rely on. The Nexus DocsTestAgent checks that every public function, class, and module has a docstring.

### Docstring Format (Google Style recommended)
```python
def calculate_score(findings: list) -> int:
    """Calculates overall review score based on findings.

    Args:
        findings: List of Finding objects from agent reports.

    Returns:
        Integer score between 0 and 100.
    """
    pass
```

### Nexus Docstring Coverage Score
- 100% coverage = all public functions/classes documented
- Below 70% = MEDIUM finding raised
- Below 40% = HIGH finding raised

---

## 4. Cyclomatic Complexity (McCabe Complexity)

### What is it?
Cyclomatic complexity measures the number of linearly independent paths through code. It is calculated by Radon via the `radon_complexity_tool.py`.

### Complexity Grades
| Rank | Score | Meaning |
|---|---|---|
| A | 1-5 | Simple, low risk |
| B | 6-10 | Moderate, acceptable |
| C | 11-15 | Complex, review recommended |
| D | 16-20 | High risk |
| E/F | 21+ | Very high, refactor urgently |

### Refactoring Complex Functions
- Extract complex logic into smaller, single-responsibility functions.
- Replace deeply nested if/else with early returns (guard clauses).
- Use dictionaries or strategy pattern instead of large elif chains.

---

## 5. Maintainability Index

### What is it?
A composite metric (0-100) measuring how maintainable code is, calculated by Radon's `mi_visit()`.

### Score Ranges
| Score | Grade | Meaning |
|---|---|---|
| 20-100 | A | Very maintainable |
| 10-19 | B | Moderately maintainable |
| 0-9 | C | Difficult to maintain |

---

## FAQs

- **Q: What does Nexus raise for too many nested loops?**
  - A: The Nested Loop Checker flags O(N²) or deeper loops as MEDIUM/HIGH performance issues.
- **Q: How is Quality Score calculated by Nexus?**
  - A: Based on Pylint score (0-10 scale, weighted) plus naming convention violations and docstring coverage percentage.
- **Q: What Pylint score is acceptable?**
  - A: Above 7.0 is generally acceptable. Below 5.0 triggers a HIGH quality finding.
