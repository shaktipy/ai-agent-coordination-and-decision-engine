"""
agents/tools/test_presence_tool.py — Test File Presence Checker
"""

import json
import os

from langchain_core.tools import tool

@tool
def test_presence_tool(filename: str) -> str:
    """
    Check whether a unit-test file exists for the given source file path (Python, JS, TS, Java, Go, C++, etc.).
    """
    if not filename or not filename.strip():
        return json.dumps({
            "tool": "test_presence",
            "status": "snippet_mode",
            "message": "Snippet mode — test presence check skipped.",
            "test_found": False,
        })

    abs_path = os.path.abspath(filename)
    if not os.path.isfile(abs_path):
        return json.dumps({
            "tool": "test_presence",
            "status": "file_not_found",
            "message": f"Source file '{filename}' not found.",
            "test_found": False,
        })

    base = os.path.basename(abs_path)
    stem, ext = os.path.splitext(base)
    src_dir = os.path.dirname(abs_path)
    tests_dir = os.path.join(src_dir, "tests")
    test_dir_alt = os.path.join(src_dir, "__tests__")

    candidates = [
        # Python
        os.path.join(src_dir,   f"test_{stem}.py"),
        os.path.join(src_dir,   f"{stem}_test.py"),
        os.path.join(tests_dir, f"test_{stem}.py"),
        os.path.join(tests_dir, f"{stem}_test.py"),
        # JS / TS
        os.path.join(src_dir,   f"{stem}.test{ext}"),
        os.path.join(src_dir,   f"{stem}.spec{ext}"),
        os.path.join(test_dir_alt, f"{stem}.test{ext}"),
        os.path.join(test_dir_alt, f"{stem}.spec{ext}"),
        # Java / C#
        os.path.join(src_dir,   f"{stem}Test{ext}"),
        os.path.join(tests_dir, f"{stem}Test{ext}"),
        # Go
        os.path.join(src_dir,   f"{stem}_test.go"),
        # C / C++
        os.path.join(src_dir,   f"test_{stem}{ext}"),
        os.path.join(tests_dir, f"test_{stem}{ext}"),
    ]

    found = [c for c in candidates if os.path.isfile(c)]

    if found:
        return json.dumps({
            "tool": "test_presence",
            "status": "found",
            "test_found": True,
            "test_files": found,
            "message": f"Test file(s) found: {', '.join(found)}",
        })

    return json.dumps({
        "tool": "test_presence",
        "status": "missing",
        "test_found": False,
        "checked_paths": candidates[:5],
        "message": f"No test file found for '{base}'.",
    })

