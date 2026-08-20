# Performance Optimisation & Code Complexity Guide

## 1. What is Cyclomatic Complexity?

Cyclomatic complexity (CC) is a quantitative measure of the number of linearly independent paths through code. It is measured by the Radon tool inside the Performance Agent.

### Formula
CC = Number of decision points (if, for, while, try, except, and, or) + 1

### Why it Matters
High CC means code is harder to test (more test cases needed), more error-prone, and harder to understand.

### Radon Grades
| Grade | CC Range | Risk |
|---|---|---|
| A | 1-5 | Low – simple, clean function |
| B | 6-10 | Moderate – acceptable for most code |
| C | 11-15 | High – consider refactoring |
| D | 16-20 | Very high – complex, hard to test |
| E | 21-25 | Very risky |
| F | 26+ | Untestable, must refactor |

---

## 2. Maintainability Index (MI)

The Maintainability Index is a composite score (0-100) based on Halstead volume, cyclomatic complexity, and source lines of code (SLOC).

### Interpretation
| MI Score | Grade | Action |
|---|---|---|
| 20-100 | A | Maintainable – no action needed |
| 10-19 | B | Moderate – review suggested |
| 0-9 | C | Poor – refactoring required |

---

## 3. Nested Loops — O(N²) Problem

### What is a Nested Loop?
A loop placed inside another loop. For large datasets, this leads to quadratic time complexity (O(N²)) which is extremely slow.

### Vulnerable Example
```python
# BAD: O(N²) — nested loops
def find_duplicates(data):
    for i in range(len(data)):
        for j in range(len(data)):   # nested loop, O(N²)
            if i != j and data[i] == data[j]:
                return True
```

### Fix (O(N) with a set)
```python
# GOOD: O(N) — using a set
def find_duplicates(data):
    seen = set()
    for item in data:
        if item in seen:
            return True
        seen.add(item)
    return False
```

### How Nexus Detects It
The `NestedLoopTool` uses AST traversal to detect loops nested 2+ levels deep and reports them as MEDIUM or HIGH performance findings.

---

## 4. Memory Management Best Practices

### Python Memory Tips
- **Use generators instead of lists** for large data:
  ```python
  # BAD: loads all into memory
  data = [x**2 for x in range(1000000)]

  # GOOD: lazy evaluation
  data = (x**2 for x in range(1000000))
  ```
- **Close file handles**: Use `with open(...)` instead of `open()` + `close()`.
- **Avoid global mutable state**: Prefer passing data as function arguments.

---

## 5. String Concatenation in Loops

### Problem
String concatenation in a loop is O(N²) because strings are immutable in Python.

### Vulnerable Example
```python
# BAD: O(N²) string concat in loop
result = ""
for item in large_list:
    result += str(item) + ", "
```

### Fix
```python
# GOOD: O(N) using join
result = ", ".join(str(item) for item in large_list)
```

---

## FAQs

- **Q: What complexity grade does Nexus flag as a finding?**
  - A: Grade C and above (CC >= 11) are flagged as MEDIUM. Grade E/F (CC >= 21) are HIGH.
- **Q: How do I fix high cyclomatic complexity?**
  - A: Break large functions into smaller helper functions. Use early returns (guard clauses) to reduce nesting. Replace `if/elif` chains with lookup dictionaries.
- **Q: Does Nexus check for memory leaks?**
  - A: Not directly. It focuses on computational complexity. Memory leak analysis requires runtime profiling tools like `tracemalloc`.
