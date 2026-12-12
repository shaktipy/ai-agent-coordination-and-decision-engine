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
            initial_data = {}
            self._write_long_term(initial_data)

    def _read_long_term(self) -> Dict[str, Any]:
        try:
            with open(self.storage_path, "r", encoding="utf-8") as f:
                data = json.load(f)
                if not isinstance(data, dict):
                    return {}
                
                # Check for legacy format
                if "past_reviews_count" in data and not isinstance(data.get("past_reviews_count"), dict):
                    # Migrate to default_session
                    migrated = {"default_session": data}
                    self._write_long_term(migrated)
                    return migrated
                
                return data
        except Exception:
            return {}

    def _write_long_term(self, data: Dict[str, Any]):
        try:
            with open(self.storage_path, "w", encoding="utf-8") as f:
                json.dump(data, f, indent=4, ensure_ascii=False)
        except Exception as e:
            print(f"Error writing long term memory: {e}")

    def _get_session_data(self, session_id: str) -> Dict[str, Any]:
        data = self._read_long_term()
        session_data = data.get(session_id, {})
        if not isinstance(session_data, dict):
            session_data = {}
        session_data.setdefault("user_preferences", {})
        session_data.setdefault("past_reviews_count", 0)
        session_data.setdefault("recurring_issues", [])
        session_data.setdefault("learnings", [])
        return session_data

    def _write_session_data(self, session_id: str, session_data: Dict[str, Any]):
        data = self._read_long_term()
        data[session_id] = session_data
        self._write_long_term(data)

    def get_long_term_summary(self, session_id: str = "default_session") -> str:
        data = self._get_session_data(session_id)
        global_data = self._get_session_data("global_rules")

        summary_lines = []
        if data.get("user_preferences"):
            summary_lines.append(f"User Preferences: {json.dumps(data['user_preferences'])}")
        
        # Merge global rules with session rules
        global_learnings = global_data.get("learnings", [])
        session_learnings = data.get("learnings", [])
        
        if global_learnings or session_learnings:
            summary_lines.append("Key Custom Guidelines / Learned Rules (MUST FOLLOW):")
            
            # Print global rules first
            if global_learnings:
                summary_lines.append("  [GLOBAL Admin Rules]:")
                for item in global_learnings:
                    text = item["text"] if isinstance(item, dict) else str(item)
                    summary_lines.append(f"    • {text}")
                    
            if session_learnings:
                summary_lines.append("  [User Rules]:")
                for item in session_learnings:
                    text = item["text"] if isinstance(item, dict) else str(item)
                    summary_lines.append(f"    • {text}")
        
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

    def add_global_rule(self, rule_text: str) -> bool:
        """Add a rule that applies to all users."""
        data = self._get_session_data("global_rules")
        learnings = data.get("learnings", [])
        learnings.append({
            "text": rule_text.strip(),
            "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        })
        data["learnings"] = learnings
        self._write_session_data("global_rules", data)
        return True

    def delete_global_rule(self, index: int) -> bool:
        """Delete a global rule by index."""
        data = self._get_session_data("global_rules")
        learnings = data.get("learnings", [])
        if 0 <= index < len(learnings):
            learnings.pop(index)
            data["learnings"] = learnings
            self._write_session_data("global_rules", data)
            return True
        return False

    def record_review_to_long_term(self, final_report: Any, session_id: str = "default_session"):
        data = self._get_session_data(session_id)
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
        self._write_session_data(session_id, data)

    def add_learning(self, note: str, session_id: str = "default_session") -> bool:
        """Add a clean, meaningful rule/preference to long-term memory."""
        cleaned_note = self._clean_note(note)
        if not cleaned_note:
            return False

        # Filter out obvious test junk
        lowered = cleaned_note.lower()
        for pat in JUNK_NOTE_PATTERNS:
            if re.search(pat, lowered):
                return False

        data = self._get_session_data(session_id)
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
        self._write_session_data(session_id, data)
        return True

    def remove_learning(self, index: int, session_id: str = "default_session") -> bool:
        """Remove a specific learning by 0-based index."""
        data = self._get_session_data(session_id)
        learnings = data.get("learnings", [])
        if 0 <= index < len(learnings):
            learnings.pop(index)
            data["learnings"] = learnings
            self._write_session_data(session_id, data)
            return True
        return False

    def clear_long_term(self, session_id: str = "default_session"):
        """Reset long-term memory storage."""
        data = {
            "user_preferences": {},
            "past_reviews_count": 0,
            "recurring_issues": [],
            "learnings": []
        }
        self._write_session_data(session_id, data)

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

    def get_full_long_term(self, session_id: str = "default_session") -> Dict[str, Any]:
        """Return the long-term memory dict for the session."""
        return self._get_session_data(session_id)

    def get_global_metrics(self) -> Dict[str, Any]:
        """Return aggregated metrics across all sessions."""
        data = self._read_long_term()
        total_reviews = 0
        total_issues = 0
        total_learnings = 0
        for session_id, session_data in data.items():
            if isinstance(session_data, dict):
                total_reviews += session_data.get("past_reviews_count", 0)
                total_issues += len(session_data.get("recurring_issues", []))
                total_learnings += len(session_data.get("learnings", []))
        return {
            "past_reviews_count": total_reviews,
            "recurring_issues_count": total_issues,
            "learned_rules_count": total_learnings
        }

    # ── Review History Methods ────────────────────────────────────────

    def save_review_to_history(self, session_id: str, code: str, filename: str, final_report: Any) -> None:
        """Persist a full review record (code + report) to session history."""
        data = self._get_session_data(session_id)
        history: List[Dict[str, Any]] = data.get("review_history", [])

        # Serialize Pydantic report to plain dict
        try:
            report_dict = final_report.model_dump(mode="json")
        except AttributeError:
            try:
                report_dict = final_report.dict()
            except Exception:
                report_dict = {}

        # Truncate code to max 15k chars to keep file size sane
        MAX_CODE = 15_000
        stored_code = code if len(code) <= MAX_CODE else code[:MAX_CODE] + "\n... (truncated)"

        entry = {
            "review_id": report_dict.get("report_id", ""),
            "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            "filename": filename or "snippet",
            "code": stored_code,
            "overall_score": report_dict.get("overall_score", 0),
            "executive_summary": report_dict.get("executive_summary", ""),
            "report": report_dict,
        }

        # Insert newest first, keep last 30
        history.insert(0, entry)
        data["review_history"] = history[:30]
        self._write_session_data(session_id, data)

    def save_remediation_to_history(self, session_id: str, review_id: str, fixed_code: str) -> bool:
        """Attach remediated (fixed) code to an existing review_history entry."""
        data = self._get_session_data(session_id)
        history: List[Dict[str, Any]] = data.get("review_history", [])
        if not history:
            return False

        MAX_CODE = 15_000
        stored_fixed = fixed_code if len(fixed_code) <= MAX_CODE else fixed_code[:MAX_CODE] + "\n... (truncated)"

        for entry in history:
            if review_id and entry.get("review_id") == review_id:
                entry["fixed_code"] = stored_fixed
                data["review_history"] = history
                self._write_session_data(session_id, data)
                return True

        return False

    def get_review_history(self, session_id: str) -> List[Dict[str, Any]]:
        """Return summary list (no code/full-report) for the history panel."""
        data = self._get_session_data(session_id)
        history = data.get("review_history", [])
        return [
            {
                "review_id": r.get("review_id", ""),
                "timestamp": r.get("timestamp", ""),
                "filename": r.get("filename", ""),
                "overall_score": r.get("overall_score", 0),
                "executive_summary": r.get("executive_summary", ""),
                "findings_count": sum(
                    len(rep.get("findings", []))
                    for rep in r.get("report", {}).get("reports", [])
                ),
            }
            for r in history
        ]

    def get_review_detail(self, session_id: str, review_id: str) -> Optional[Dict[str, Any]]:
        """Return the full review record including code and report for a given review_id."""
        data = self._get_session_data(session_id)
        for r in data.get("review_history", []):
            if r.get("review_id") == review_id:
                return r
        return None

    def delete_review_from_history(self, session_id: str, review_id: str) -> bool:
        """Remove a specific review from history by review_id."""
        data = self._get_session_data(session_id)
        history = data.get("review_history", [])
        new_history = [r for r in history if r.get("review_id") != review_id]
        if len(new_history) == len(history):
            return False
        data["review_history"] = new_history
        self._write_session_data(session_id, data)
        return True

