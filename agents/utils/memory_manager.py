"""
agents/utils/memory_manager.py — Memory Manager for Short-Term and Long-Term Memory
"""

import os
import json
import re
from datetime import datetime
from typing import Dict, List, Any, Optional

MEMORY_FILE = "long_term_memory.json"

JUNK_NOTE_PATTERNS = [
    r"^test",
    r"^asdf",
    r"^learning\d*",
    r"^123",
    r"^abc"
]

class MemoryManager:
    def __init__(self, storage_path: str = MEMORY_FILE):
        self.storage_path = storage_path
        # Short-term memory: Dict mapping session_id -> list of chat messages/turns
        self.short_term_db: Dict[str, List[Dict[str, Any]]] = {}
        self._init_long_term()

    def _init_long_term(self):
        if not os.path.exists(self.storage_path):
            initial_data = {
                "user_preferences": {},
                "past_reviews_count": 0,
                "recurring_issues": [],
                "learnings": []
            }
            self._write_long_term(initial_data)

    def _read_long_term(self) -> Dict[str, Any]:
        try:
            with open(self.storage_path, "r", encoding="utf-8") as f:
                data = json.load(f)
                if not isinstance(data, dict):
                    data = {}
                data.setdefault("user_preferences", {})
                data.setdefault("past_reviews_count", 0)
                data.setdefault("recurring_issues", [])
                data.setdefault("learnings", [])
                return data
        except Exception:
            return {
                "user_preferences": {},
                "past_reviews_count": 0,
                "recurring_issues": [],
                "learnings": []
            }

    def _write_long_term(self, data: Dict[str, Any]):
        try:
            with open(self.storage_path, "w", encoding="utf-8") as f:
                json.dump(data, f, indent=4, ensure_ascii=False)
        except Exception as e:
            print(f"Error writing long term memory: {e}")

    def get_long_term_summary(self) -> str:
        data = self._read_long_term()
        summary_lines = []
        if data.get("user_preferences"):
            summary_lines.append(f"User Preferences: {json.dumps(data['user_preferences'])}")
        
        learnings = data.get("learnings", [])
        if learnings:
            summary_lines.append("Key Custom Guidelines / Learned Rules (MUST FOLLOW):")
            for item in learnings:
                text = item["text"] if isinstance(item, dict) else str(item)
                summary_lines.append(f"  • {text}")
        
        recurring = data.get("recurring_issues", [])
        if recurring:
            summary_lines.append("Top Recurring Technical Debt Issues from Past Audits:")
            for issue in recurring[:10]:
                if isinstance(issue, dict):
                    title = issue.get("title", "Unknown issue")
                    agent = issue.get("agent", "Agent")
                    count = issue.get("occurrences", 1)
                    sev = issue.get("severity", "MEDIUM")
                    summary_lines.append(f"  • [{sev}] {title} (Seen {count}x across reviews, reported by {agent})")
                else:
                    summary_lines.append(f"  • {issue}")

        summary_lines.append(f"Total historical reviews conducted: {data.get('past_reviews_count', 0)}")
        return "\n".join(summary_lines)

    def record_review_to_long_term(self, final_report: Any):
        data = self._read_long_term()
        data["past_reviews_count"] = data.get("past_reviews_count", 0) + 1
        
        existing_issues: List[Dict[str, Any]] = []
        raw_existing = data.get("recurring_issues", [])
        
        # Migrate old string-format recurring issues if present
        for item in raw_existing:
            if isinstance(item, dict):
                existing_issues.append(item)
            elif isinstance(item, str):
                parts = item.split(": ", 1)
                agent = parts[0] if len(parts) > 1 else "Reviewer Agent"
                title = parts[1] if len(parts) > 1 else item
                existing_issues.append({
                    "id": re.sub(r'[^a-z0-9_]', '_', title.lower()),
                    "title": title,
                    "agent": agent,
                    "severity": "MEDIUM",
                    "occurrences": 1,
                    "last_seen": datetime.now().strftime("%Y-%m-%d %H:%M:%S")
                })

        now_str = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        reports = getattr(final_report, "reports", [])
        
        for rep in reports:
            agent_name = getattr(rep, "agent_name", "Review Agent")
            findings = getattr(rep, "findings", [])
            for finding in findings:
                sev = getattr(finding, "severity", "medium").upper()
                if sev in ("CRITICAL", "HIGH", "MEDIUM"):
                    title = getattr(finding, "title", "").strip()
                    if not title:
                        continue
                    issue_id = re.sub(r'[^a-z0-9_]', '_', title.lower())
                    
                    # Search if already tracked
                    matched = False
                    for existing in existing_issues:
                        if existing.get("id") == issue_id or existing.get("title", "").lower() == title.lower():
                            existing["occurrences"] = existing.get("occurrences", 1) + 1
                            existing["last_seen"] = now_str
                            existing["severity"] = sev
                            existing["agent"] = agent_name
                            matched = True
                            break
                    if not matched:
                        existing_issues.append({
                            "id": issue_id,
                            "title": title,
                            "agent": agent_name,
                            "severity": sev,
                            "occurrences": 1,
                            "last_seen": now_str
                        })

        # Sort recurring issues by occurrences (highest first)
        existing_issues.sort(key=lambda x: x.get("occurrences", 1), reverse=True)
        data["recurring_issues"] = existing_issues[:25]
        self._write_long_term(data)

    def add_learning(self, note: str) -> bool:
        """Add a clean, meaningful rule/preference to long-term memory."""
        cleaned_note = self._clean_note(note)
        if not cleaned_note:
            return False

        # Filter out obvious test junk
        lowered = cleaned_note.lower()
        for pat in JUNK_NOTE_PATTERNS:
            if re.search(pat, lowered):
                return False

        data = self._read_long_term()
        learnings = data.get("learnings", [])

        # Standardize learnings format: list of dicts with text and timestamp
        normalized_learnings = []
        for l in learnings:
            if isinstance(l, dict):
                normalized_learnings.append(l)
            elif isinstance(l, str) and l.strip():

                if not any(re.search(pat, l.lower()) for pat in JUNK_NOTE_PATTERNS):
                    normalized_learnings.append({
                        "text": l.strip(),
                        "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M:%S")
                    })

        # Check for duplicates
        for existing in normalized_learnings:
            if existing.get("text", "").lower() == cleaned_note.lower():
                existing["timestamp"] = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
                data["learnings"] = normalized_learnings
                self._write_long_term(data)
                return True

        normalized_learnings.append({
            "text": cleaned_note,
            "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        })

        data["learnings"] = normalized_learnings[-20:]
        self._write_long_term(data)
        return True

    def remove_learning(self, index: int) -> bool:
        """Remove a specific learning by 0-based index."""
        data = self._read_long_term()
        learnings = data.get("learnings", [])
        if 0 <= index < len(learnings):
            learnings.pop(index)
            data["learnings"] = learnings
            self._write_long_term(data)
            return True
        return False

    def clear_long_term(self):
        """Reset long-term memory storage."""
        data = {
            "user_preferences": {},
            "past_reviews_count": 0,
            "recurring_issues": [],
            "learnings": []
        }
        self._write_long_term(data)

    @staticmethod
    def _clean_note(raw_note: str) -> str:
        note = raw_note.strip()
        # Remove leading punctuation or filler phrases like "that", "to", "always", etc.
        note = re.sub(r'^(that\s+|to\s+|please\s+|we\s+should\s+|always\s+)', '', note, flags=re.IGNORECASE).strip()
        if note:
            # Capitalize first letter
            note = note[0].upper() + note[1:]
        return note

    @staticmethod
    def extract_remember_note(query: str) -> Optional[str]:
        """Detect 'remember' anywhere in the user query and extract the actual instruction note.
        
        Examples:
          - "remember to use type annotations in python" -> "Use type annotations in python"
          - "please remember that we do not use eval" -> "Do not use eval"
          - "remember: check for hardcoded secrets" -> "Check for hardcoded secrets"
        """
        if not query or not query.strip():
            return None

        q = query.strip()
        match = re.search(r'\bremember(?:\s+(?:that|to|this|note|always|:)|\b)\s*(.+)', q, re.IGNORECASE | re.DOTALL)
        if match:
            extracted = match.group(1).strip()
            # If extracted is too short (e.g. 1-2 chars), ignore
            if len(extracted) >= 3:
                return extracted

        return None

    # Short-Term Memory Methods
    def get_short_term(self, session_id: str) -> List[Dict[str, Any]]:
        return self.short_term_db.setdefault(session_id, [])

    def add_to_short_term(self, session_id: str, role: str, content: str):
        history = self.get_short_term(session_id)
        history.append({"role": role, "content": content})
        self.short_term_db[session_id] = history[-10:]

    def clear_short_term(self, session_id: str):
        if session_id in self.short_term_db:
            del self.short_term_db[session_id]

    def get_full_long_term(self) -> Dict[str, Any]:
        """Return the entire long-term memory dict for the history API."""
        return self._read_long_term()


