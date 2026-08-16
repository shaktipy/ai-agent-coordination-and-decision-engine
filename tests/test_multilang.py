"""
tests/test_multilang.py — Unit Tests for Multi-Language Analysis Engine
"""

import pytest
from agents.utils.lang_detector import detect_language
from agents.tools.unsafe_function_tool import unsafe_function_tool
from agents.tools.nested_loop_tool import nested_loop_detector_tool
from agents.tools.docstring_coverage_tool import docstring_coverage_tool

def test_detect_language_by_filename():
    assert detect_language("", "app.js")[0] == "javascript"
    assert detect_language("", "service.ts")[0] == "typescript"
    assert detect_language("", "Main.java")[0] == "java"
    assert detect_language("", "server.go")[0] == "go"
    assert detect_language("", "main.cpp")[0] == "cpp"
    assert detect_language("", "script.py")[0] == "python"

def test_detect_language_by_heuristics():
    js_code = "const express = require('express'); const app = express();"
    assert detect_language(js_code)[0] == "javascript"

    java_code = "public class Main { public static void main(String[] args) { System.out.println(\"Hello\"); } }"
    assert detect_language(java_code)[0] == "java"

    cpp_code = "#include <iostream>\nint main() { std::cout << \"Hello World\"; return 0; }"
    assert detect_language(cpp_code)[0] == "cpp"

def test_unsafe_function_tool_multilang():
    # JavaScript eval and innerHTML
    js_unsafe = "function run(input) { eval(input); document.getElementById('app').innerHTML = input; }"
    res_json = unsafe_function_tool.invoke(js_unsafe)
    assert "eval()" in res_json or "innerHTML" in res_json

    # C strcpy and gets
    c_unsafe = "void foo(char* str) { char buf[10]; strcpy(buf, str); gets(buf); }"
    res_c = unsafe_function_tool.invoke(c_unsafe)
    assert "strcpy()" in res_c or "gets()" in res_c

def test_nested_loop_tool_multilang():
    js_nested = """
    function matrix(arr) {
        for (let i = 0; i < arr.length; i++) {
            for (let j = 0; j < arr[i].length; j++) {
                console.log(arr[i][j]);
            }
        }
    }
    """
    res = nested_loop_detector_tool.invoke(js_nested)
    assert "nested_loop" in res

def test_docstring_coverage_tool_multilang():
    js_docs = """
    /**
     * Calculates sum of two numbers
     */
    function add(a, b) {
        return a + b;
    }

    function multiply(a, b) {
        return a * b;
    }
    """
    res = docstring_coverage_tool.invoke(js_docs)
    assert "docstring_coverage" in res
