"""
benchmark.py — Performance & Decision Quality Benchmark Suite
=============================================================
Usage:
    python benchmark.py
"""

import time
import json
from agents.orchestrator import MasterOrchestrator
from agents.aggregator import Aggregator
from agents.utils.memory_manager import MemoryManager

SAMPLE_CODE_CLEAN = """
def add_numbers(a: int, b: int) -> int:
    \"\"\"Add two numbers and return the result.\"\"\"
    return a + b
"""

SAMPLE_CODE_VULNERABLE = """
import os

API_KEY = os.getenv("STRIPE_API_KEY")

def execute_user_code(user_input):
    return eval(user_input)

def compute_nested(data):
    for i in data:
        for j in data:
            for k in data:
                print(i, j, k)
"""

def run_benchmark():
    print("=" * 60)
    print("🚀 AI Agent Coordination Engine — Performance Benchmark")
    print("=" * 60)

    orchestrator = MasterOrchestrator()
    aggregator = Aggregator()
    memory_manager = MemoryManager()

    # 1. Router Benchmark
    print("\n[1/4] Testing Router Decision Latency...")
    start = time.perf_counter()
    focus_security = orchestrator.route_request("Check hardcoded secrets and security risk")
    focus_perf = orchestrator.route_request("Analyze loop complexity and execution speed")
    focus_full = orchestrator.route_request("Review this code completely")
    router_time = (time.perf_counter() - start) * 1000 / 3
    print(f"  ✓ Average Routing Time: {router_time:.2f} ms")
    print(f"  ✓ Security Route: {focus_security}")
    print(f"  ✓ Performance Route: {focus_perf}")
    print(f"  ✓ Full Route: {focus_full}")

    # 2. Clean Code Review Benchmark
    print("\n[2/4] Executing Workflow on Clean Code Snippet...")
    start = time.perf_counter()
    clean_reports = orchestrator.run_review(SAMPLE_CODE_CLEAN, "clean.py")
    clean_final = aggregator.aggregate(clean_reports)
    clean_duration = time.perf_counter() - start
    print(f"  ✓ Workflow Completion Time: {clean_duration:.2f} s")
    print(f"  ✓ Computed Health Score: {clean_final.score}/100")
    print(f"  ✓ Findings Count: {clean_final.total_findings}")

    # 3. Vulnerable Code Review Benchmark
    print("\n[3/4] Executing Workflow on Vulnerable/Complex Code Snippet...")
    start = time.perf_counter()
    vuln_reports = orchestrator.run_review(SAMPLE_CODE_VULNERABLE, "vulnerable.py")
    vuln_final = aggregator.aggregate(vuln_reports)
    vuln_duration = time.perf_counter() - start
    print(f"  ✓ Workflow Completion Time: {vuln_duration:.2f} s")
    print(f"  ✓ Computed Health Score: {vuln_final.score}/100")
    print(f"  ✓ Findings Count: {vuln_final.total_findings}")

    # 4. Memory Manager & Decision Retention Benchmark
    print("\n[4/4] Testing Memory Operations & Rule Extraction...")
    start = time.perf_counter()
    extracted_rule = MemoryManager.extract_remember_note("please remember that we do not allow hardcoded keys")
    success = memory_manager.add_learning(extracted_rule or "Do not allow hardcoded keys")
    memory_manager.record_review_to_long_term(vuln_final)
    mem_summary = memory_manager.get_long_term_summary()
    mem_time = (time.perf_counter() - start) * 1000
    print(f"  ✓ Memory Write & Read Latency: {mem_time:.2f} ms")
    print(f"  ✓ Rule Extraction Success: {success} ('{extracted_rule}')")
    print(f"  ✓ Tracked Recurring Issues: {len(memory_manager._read_long_term().get('recurring_issues', []))}")

    print("\n" + "=" * 60)
    print("✅ Benchmark Completed Successfully!")
    print("=" * 60 + "\n")

if __name__ == "__main__":
    run_benchmark()
