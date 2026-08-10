"""
tests/test_performance.py — Performance & Memory Integration Tests
"""

import time
from agents.orchestrator import MasterOrchestrator
from agents.aggregator import Aggregator
from agents.utils.memory_manager import MemoryManager

def test_router_performance():
    orchestrator = MasterOrchestrator()
    start = time.perf_counter()
    res = orchestrator.route_request("Check hardcoded credentials")
    duration = time.perf_counter() - start
    assert res == "SECURITY"
    assert duration < 1.0  # Router must respond within 1 second

def test_memory_manager_rule_retention(tmp_path):
    mem_file = tmp_path / "test_memory.json"
    mem = MemoryManager(storage_path=str(mem_file))
    
    note = mem.extract_remember_note("remember to use type annotations")
    assert note == "use type annotations"
    
    added = mem.add_learning(note)
    assert added is True
    
    data = mem.get_full_long_term()
    assert len(data["learnings"]) == 1
    assert data["learnings"][0]["text"] == "Use type annotations"

def test_recurring_issues_structure(tmp_path):
    mem_file = tmp_path / "test_memory2.json"
    mem = MemoryManager(storage_path=str(mem_file))
    
    class FakeFinding:
        severity = "HIGH"
        title = "Hardcoded Password"

    class FakeReport:
        agent_name = "Security Agent"
        findings = [FakeFinding()]

    class FakeFinalReport:
        reports = [FakeReport()]

    mem.record_review_to_long_term(FakeFinalReport())
    data = mem.get_full_long_term()
    assert len(data["recurring_issues"]) == 1
    issue = data["recurring_issues"][0]
    assert issue["title"] == "Hardcoded Password"
    assert issue["occurrences"] == 1
    assert issue["severity"] == "HIGH"
