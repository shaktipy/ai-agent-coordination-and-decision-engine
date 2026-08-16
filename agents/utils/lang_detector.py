"""
agents/utils/lang_detector.py — Language Detection Utility
"""

import os
import re
from typing import Tuple

EXTENSION_MAP = {
    ".py": "python",
    ".js": "javascript",
    ".jsx": "javascript",
    ".ts": "typescript",
    ".tsx": "typescript",
    ".java": "java",
    ".c": "c",
    ".cpp": "cpp",
    ".cc": "cpp",
    ".cxx": "cpp",
    ".h": "c",
    ".hpp": "cpp",
    ".go": "go",
    ".rs": "rust",
    ".cs": "csharp",
    ".php": "php",
    ".rb": "ruby",
}

def detect_language(code: str, filename: str = "") -> Tuple[str, str]:
    """
    Detect the programming language from filename extension or code syntax heuristics.
    Returns tuple: (language_key, display_name)
    """
    if filename:
        ext = os.path.splitext(filename.lower())[1]
        if ext in EXTENSION_MAP:
            lang = EXTENSION_MAP[ext]
            return lang, lang.capitalize()

    code_sample = code.strip()

    if re.search(r'^\s*(def |class |import |from \w+ import|if __name__ ==)', code_sample, re.MULTILINE):
        return "python", "Python"
    if re.search(r'^\s*(import React|const |let |var |function |console\.log|export default)', code_sample, re.MULTILINE):
        return "javascript", "JavaScript"
    if re.search(r'^\s*(interface |type |namespace |import .* from|\w+:\s*(string|number|boolean|any))', code_sample, re.MULTILINE):
        return "typescript", "TypeScript"
    if re.search(r'^\s*(public class |private |protected |System\.out\.println|import java\.)', code_sample, re.MULTILINE):
        return "java", "Java"
    if re.search(r'^\s*(#include <|std::|int main\(|printf\(|cout <<)', code_sample, re.MULTILINE):
        return "cpp", "C/C++"
    if re.search(r'^\s*(package main|func |import \(|fmt\.Println)', code_sample, re.MULTILINE):
        return "go", "Go"
    if re.search(r'^\s*(fn main|let mut |use std::|println!|match )', code_sample, re.MULTILINE):
        return "rust", "Rust"
    if re.search(r'^\s*(using System;|namespace |Console\.WriteLine)', code_sample, re.MULTILINE):
        return "csharp", "C#"
    if re.search(r'^\s*(<\?php|\$this->|echo |\$val =)', code_sample, re.MULTILINE):
        return "php", "PHP"

    return "python", "Python"
