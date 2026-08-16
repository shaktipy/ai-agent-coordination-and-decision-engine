"""
agents/tools/nested_loop_tool.py — Nested Loop Detector
"""

import ast
import json
import re
from langchain_core.tools import tool

class _LoopDepthVisitor(ast.NodeVisitor):
    def __init__(self):
        self.findings = []
        self._loop_stack = []

    def _enter_loop(self, node):
        self._loop_stack.append(node.lineno)
        depth = len(self._loop_stack)
        if depth >= 2:
            self.findings.append({
                "type":        "nested_loop",
                "depth":       depth,
                "line":        node.lineno,
                "outer_lines": list(self._loop_stack[:-1]),
                "reason": (
                    f"Loop nested {depth} levels deep starting at line {node.lineno}. "
                    f"This may indicate O(n^{depth}) time complexity."
                ),
            })
        self.generic_visit(node)
        self._loop_stack.pop()

    def visit_For(self, node):
        self._enter_loop(node)

    def visit_While(self, node):
        self._enter_loop(node)

def _scan_multilang_nested_loops(code: str) -> list:
    findings = []
    lines = code.splitlines()
    loop_stack = []

    loop_kw_regex = re.compile(r'\b(for|while|forEach)\b')

    for idx, line in enumerate(lines, 1):
        # Count opening/closing braces or indentation changes
        stripped = line.strip()
        if loop_kw_regex.search(stripped) and not stripped.startswith('//') and not stripped.startswith('#'):
            loop_stack.append(idx)
            depth = len(loop_stack)
            if depth >= 2:
                findings.append({
                    "type": "nested_loop",
                    "depth": depth,
                    "line": idx,
                    "outer_lines": list(loop_stack[:-1]),
                    "reason": f"Loop nested {depth} levels deep starting at line {idx}. May cause high time complexity."
                })
        elif '}' in stripped or (stripped == '' and len(loop_stack) > 0):
            if loop_stack and ('}' in stripped):
                loop_stack.pop()

    return findings

@tool
def nested_loop_detector_tool(code: str) -> str:
    """
    Detect deeply nested loops in source code (Python, JS/TS, Java, C/C++, Go, etc.).
    """
    findings = []
    try:
        tree = ast.parse(code)
        visitor = _LoopDepthVisitor()
        visitor.visit(tree)
        findings = visitor.findings
    except SyntaxError:
        findings = _scan_multilang_nested_loops(code)

    if not findings:
        return json.dumps({
            "tool": "nested_loop_detector",
            "status": "clean",
            "message": "No deeply nested loops detected.",
            "findings": [],
        })

    return json.dumps({
        "tool": "nested_loop_detector",
        "status": "findings",
        "count": len(findings),
        "findings": findings,
    })

