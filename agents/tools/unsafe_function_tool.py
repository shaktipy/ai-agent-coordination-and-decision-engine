"""
agents/tools/unsafe_function_tool.py — Unsafe Function Detector
"""

import ast
import json
import re
from langchain_core.tools import tool

_DANGEROUS_CALLS = {
    "eval":         "eval() executes arbitrary Python expressions — a remote code execution risk.",
    "exec":         "exec() executes arbitrary Python code — avoid unless absolutely necessary.",
}

_DANGEROUS_ATTR_CALLS = [
    ("pickle",      "loads",  "pickle.loads() can execute arbitrary code during deserialisation."),
    ("os",          "system", "os.system() passes commands directly to the shell — prefer subprocess."),
]

_MULTILANG_PATTERNS = [
    (r'\beval\s*\(', "eval()", "Executes arbitrary expressions — remote code execution risk (Python/JS/PHP)."),
    (r'\bexec\s*\(', "exec()", "Executes arbitrary code or shell process — security risk."),
    (r'\binnerHTML\b', "innerHTML", "Direct innerHTML assignment allows Cross-Site Scripting (XSS) attacks in JS/TS."),
    (r'\bdocument\.write\s*\(', "document.write()", "document.write can cause DOM-based XSS vulnerabilities in JS/TS."),
    (r'\bdangerouslySetInnerHTML\b', "dangerouslySetInnerHTML", "React prop dangerouslySetInnerHTML bypasses XSS protection."),
    (r'\bstrcpy\s*\(', "strcpy()", "Unbounded string copy in C/C++ leads to buffer overflow risks."),
    (r'\bgets\s*\(', "gets()", "gets() is unsafe and removed in C11 due to severe buffer overflow risks."),
    (r'\bRuntime\.getRuntime\(\)\.exec\s*\(', "Runtime.exec()", "Java process execution can lead to OS command injection."),
    (r'\bProcessBuilder\b', "ProcessBuilder", "Java ProcessBuilder requires careful argument sanitization."),
    (r'\bunserialize\s*\(', "unserialize()", "PHP object deserialization leads to remote code execution risks."),
    (r'\bshell_exec\s*\(', "shell_exec()", "Executes shell commands directly — critical security risk in PHP."),
    (r'\bsystem\s*\(', "system()", "Direct system shell call — security risk across C/C++/PHP/Ruby."),
]

class _UnsafeVisitor(ast.NodeVisitor):
    def __init__(self):
        self.findings = []

    def visit_Call(self, node: ast.Call):
        if isinstance(node.func, ast.Name):
            name = node.func.id
            if name in _DANGEROUS_CALLS:
                self.findings.append({
                    "line":    node.lineno,
                    "pattern": name,
                    "reason":  _DANGEROUS_CALLS[name],
                })
        elif isinstance(node.func, ast.Attribute):
            obj = ""
            if isinstance(node.func.value, ast.Name):
                obj = node.func.value.id
            attr = node.func.attr

            for mod, fn, reason in _DANGEROUS_ATTR_CALLS:
                if obj == mod and attr == fn:
                    self.findings.append({
                        "line":    node.lineno,
                        "pattern": f"{mod}.{fn}",
                        "reason":  reason,
                    })

        self.generic_visit(node)

def _scan_multilang_patterns(code: str) -> list:
    findings = []
    lines = code.splitlines()
    for idx, line in enumerate(lines, 1):
        for pattern, name, reason in _MULTILANG_PATTERNS:
            if re.search(pattern, line):
                findings.append({
                    "line": idx,
                    "pattern": name,
                    "reason": reason
                })
    return findings

@tool
def unsafe_function_tool(code: str) -> str:
    """
    Scan source code (Python, JS, TS, Java, C/C++, Go, PHP, etc.) for dangerous built-ins and unsafe patterns.
    """
    findings = []
    is_python = True
    try:
        tree = ast.parse(code)
        visitor = _UnsafeVisitor()
        visitor.visit(tree)
        findings.extend(visitor.findings)
    except SyntaxError:
        is_python = False

    # Run multi-language regex scanner fallback/supplement
    multilang_findings = _scan_multilang_patterns(code)
    # Deduplicate findings by line & pattern
    existing = {(f["line"], f["pattern"]) for f in findings}
    for mf in multilang_findings:
        if (mf["line"], mf["pattern"]) not in existing:
            findings.append(mf)

    if not findings:
        return json.dumps({
            "tool": "unsafe_function_scan",
            "status": "clean",
            "message": "No dangerous function calls detected.",
            "findings": [],
        })

    return json.dumps({
        "tool": "unsafe_function_scan",
        "status": "findings",
        "count": len(findings),
        "findings": findings,
    })

