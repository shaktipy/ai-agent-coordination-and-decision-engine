"""
agents/tools/docstring_coverage_tool.py — Docstring Coverage Analyser
"""

import ast
import json
import re
from langchain_core.tools import tool

def _has_docstring(node) -> bool:
    return (
        isinstance(node.body, list)
        and node.body
        and isinstance(node.body[0], ast.Expr)
        and isinstance(node.body[0].value, ast.Constant)
        and isinstance(node.body[0].value.value, str)
    )

def _scan_multilang_docs(code: str) -> dict:
    # Scan for functions/classes in C/C++/Java/JS/TS/Go/Rust
    lines = code.splitlines()
    fn_class_pattern = re.compile(r'^\s*(public|private|protected|async|export|function|class|fn|func|def)\s+([A-Za-z0-9_]+)')
    
    total = 0
    documented = 0
    missing = []

    for idx, line in enumerate(lines, 1):
        match = fn_class_pattern.match(line)
        if match:
            item_name = match.group(2)
            if item_name.startswith('_'):
                continue
            total += 1
            # Check previous 3 lines for doc comment JSDoc /** */ or //
            has_doc = False
            start_idx = max(0, idx - 4)
            prev_block = "\n".join(lines[start_idx:idx-1])
            if '/**' in prev_block or '///' in prev_block or '//' in prev_block or '/*' in prev_block:
                has_doc = True

            if has_doc:
                documented += 1
            else:
                missing.append({
                    "kind": "function/class",
                    "name": item_name,
                    "line": idx
                })

    if total == 0:
        return {
            "tool": "docstring_coverage",
            "status": "no_items",
            "message": "No public items found.",
            "coverage_pct": 100,
            "findings": []
        }

    coverage = round((documented / total) * 100, 1)
    return {
        "tool": "docstring_coverage",
        "status": "clean" if coverage == 100 else "findings",
        "total_items": total,
        "documented": documented,
        "coverage_pct": coverage,
        "missing_count": len(missing),
        "findings": missing
    }

@tool
def docstring_coverage_tool(code: str) -> str:
    """
    Analyse docstring and documentation comment coverage of public entities in source code (Python, JS/TS, Java, C/C++, Go, Rust).
    """
    try:
        tree = ast.parse(code)
        total = 0
        documented = 0
        missing = []

        for node in ast.walk(tree):
            if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
                if node.name.startswith("_"):
                    continue
                total += 1
                if _has_docstring(node):
                    documented += 1
                else:
                    missing.append({
                        "kind": "function",
                        "name": node.name,
                        "line": node.lineno,
                    })
            elif isinstance(node, ast.ClassDef):
                if node.name.startswith("_"):
                    continue
                total += 1
                if _has_docstring(node):
                    documented += 1
                else:
                    missing.append({
                        "kind": "class",
                        "name": node.name,
                        "line": node.lineno,
                    })

        if total == 0:
            return json.dumps({
                "tool": "docstring_coverage",
                "status": "no_items",
                "message": "No public items found.",
                "coverage_pct": 100,
                "findings": [],
            })

        coverage = round((documented / total) * 100, 1)
        status = "clean" if coverage == 100 else "findings"

        return json.dumps({
            "tool": "docstring_coverage",
            "status": status,
            "total_items": total,
            "documented":  documented,
            "coverage_pct": coverage,
            "missing_count": len(missing),
            "findings": missing,
        })
    except SyntaxError:
        result = _scan_multilang_docs(code)
        return json.dumps(result)

