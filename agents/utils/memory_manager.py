"""
agents/utils/memory_manager.py — Memory Manager
==============================================
- Short-Term Memory: LangGraph MemorySaver checkpointer (thread_id = session_id)
- Long-Term Memory:  Supabase PostgREST (`nexus_memory_sessions` table),
                     with local SQLite fallback when offline or in isolated tests.
"""

import json
import os
import re
import sqlite3
from datetime import datetime
from typing import Any, Dict, List, Optional, TypedDict

import requests
from langgraph.checkpoint.memory import MemorySaver
from langgraph.graph import END, StateGraph

DEFAULT_SQLITE_PATH = os.path.join(
    os.path.dirname(os.path.dirname(os.path.dirname(__file__))),
    "data",
    "long_term_memory.db",
)

JUNK_NOTE_PATTERNS = [
    r"^test",
    r"^asdf",
    r"^learning\d*",
    r"^123",
    r"^abc",
]


class _ShortTermState(TypedDict):
    turns: List[Dict[str, Any]]
    append_turn: Optional[Dict[str, Any]]
    clear: bool


def _short_term_node(state: _ShortTermState) -> Dict[str, Any]:
    if state.get("clear"):
        return {"turns": [], "append_turn": None, "clear": False}
    turns = list(state.get("turns") or [])
    new_turn = state.get("append_turn")
    if new_turn:
        turns.append(new_turn)
        turns = turns[-10:]
    return {"turns": turns, "append_turn": None, "clear": False}


def _load_supabase_config() -> tuple[str, str]:
    """Load Supabase URL and API key (preferring service role key on backend)."""
    url = os.getenv("SUPABASE_URL", "").strip().rstrip("/")
    key = (
        os.getenv("SUPABASE_SERVICE_ROLE_KEY", "").strip()
        or os.getenv("SUPABASE_KEY", "").strip()
    )
    if not url or not key:
        config_js = os.path.join(
            os.path.dirname(os.path.dirname(os.path.dirname(__file__))),
            "web",
            "config.js",
        )
        if os.path.exists(config_js):
            try:
                with open(config_js, "r", encoding="utf-8") as f:
                    content = f.read()
                if not url:
                    m_url = re.search(r"SUPABASE_URL\s*:\s*['\"]([^'\"]+)['\"]", content)
                    if m_url:
                        url = m_url.group(1).strip().rstrip("/")
                if not key:
                    m_key = re.search(r"SUPABASE_KEY\s*:\s*['\"]([^'\"]+)['\"]", content)
                    if m_key:
                        key = m_key.group(1).strip()
            except Exception:
                pass
    return url, key


class MemoryManager:
    def __init__(self, storage_path: Optional[str] = None):
        # If an explicit storage_path is passed (e.g. pytest tmp_path), run in isolated SQLite mode
        self._isolated_mode = storage_path is not None
        self.db_path = storage_path or DEFAULT_SQLITE_PATH
        self._supabase_url, self._supabase_key = _load_supabase_config()
        self._supabase_table = os.getenv("SUPABASE_MEMORY_TABLE", "nexus_memory_sessions")

        # Short-term memory via LangGraph MemorySaver checkpointer
        self._checkpointer = MemorySaver()
        st_workflow = StateGraph(_ShortTermState)
        st_workflow.add_node("memory_step", _short_term_node)
        st_workflow.set_entry_point("memory_step")
        st_workflow.add_edge("memory_step", END)
        self._short_term_graph = st_workflow.compile(checkpointer=self._checkpointer)

        self._init_sqlite()

    def _init_sqlite(self) -> None:
        parent = os.path.dirname(self.db_path)
        if parent:
            os.makedirs(parent, exist_ok=True)
        with sqlite3.connect(self.db_path) as conn:
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS memory_sessions (
                    session_id TEXT PRIMARY KEY,
                    data TEXT NOT NULL,
                    updated_at TEXT NOT NULL
                )
                """
            )
            conn.commit()

    def _supabase_enabled(self) -> bool:
        return (
            not self._isolated_mode
            and bool(self._supabase_url)
            and bool(self._supabase_key)
        )

    def _supabase_headers(self, prefer: Optional[str] = None) -> Dict[str, str]:
        headers = {
            "apikey": self._supabase_key,
            "Authorization": f"Bearer {self._supabase_key}",
            "Content-Type": "application/json",
        }
        if prefer:
            headers["Prefer"] = prefer
        return headers

    def _read_long_term(self) -> Dict[str, Any]:
        """Read all session dicts from Supabase, falling back to SQLite."""
        if self._supabase_enabled():
            try:
                resp = requests.get(
                    f"{self._supabase_url}/rest/v1/{self._supabase_table}?select=session_id,data",
                    headers=self._supabase_headers(),
                    timeout=6,
                )
                if resp.status_code == 200:
                    rows = resp.json() or []
                    return {
                        row["session_id"]: (row.get("data") or {})
                        for row in rows
                        if isinstance(row, dict) and row.get("session_id")
                    }
            except requests.RequestException:
                pass

        with sqlite3.connect(self.db_path) as conn:
            rows = conn.execute("SELECT session_id, data FROM memory_sessions").fetchall()
        result: Dict[str, Any] = {}
        for sid, raw in rows:
            try:
                result[sid] = json.loads(raw)
            except Exception:
                result[sid] = {}
        return result

    def _get_session_data(self, session_id: str) -> Dict[str, Any]:
        session_data: Dict[str, Any] = {}
        loaded_from_supabase = False

        if self._supabase_enabled():
            try:
                resp = requests.get(
                    f"{self._supabase_url}/rest/v1/{self._supabase_table}",
                    params={"session_id": f"eq.{session_id}", "select": "data"},
                    headers=self._supabase_headers(),
                    timeout=6,
                )
                if resp.status_code == 200:
                    rows = resp.json() or []
                    if rows and isinstance(rows[0], dict):
                        session_data = rows[0].get("data") or {}
                    loaded_from_supabase = True
            except requests.RequestException:
                pass

        if not loaded_from_supabase:
            with sqlite3.connect(self.db_path) as conn:
                row = conn.execute(
                    "SELECT data FROM memory_sessions WHERE session_id = ?",
                    (session_id,),
                ).fetchone()
            if row:
                try:
                    session_data = json.loads(row[0])
                except Exception:
                    session_data = {}

        if not isinstance(session_data, dict):
            session_data = {}
        session_data.setdefault("user_preferences", {})
        session_data.setdefault("past_reviews_count", 0)
        session_data.setdefault("recurring_issues", [])
        session_data.setdefault("learnings", [])
        return session_data

    def _write_session_data(self, session_id: str, session_data: Dict[str, Any]) -> None:
        now_iso = datetime.utcnow().isoformat()

        # Always keep local SQLite updated as cache/fallback
        with sqlite3.connect(self.db_path) as conn:
            conn.execute(
                """
                INSERT INTO memory_sessions (session_id, data, updated_at)
                VALUES (?, ?, ?)
                ON CONFLICT(session_id) DO UPDATE SET
                    data = excluded.data,
                    updated_at = excluded.updated_at
                """,
                (session_id, json.dumps(session_data, ensure_ascii=False), now_iso),
            )
            conn.commit()

        if self._supabase_enabled():
            try:
                requests.post(
                    f"{self._supabase_url}/rest/v1/{self._supabase_table}",
                    params={"on_conflict": "session_id"},
                    headers=self._supabase_headers(prefer="resolution=merge-duplicates"),
                    json={
                        "session_id": session_id,
                        "data": session_data,
                        "updated_at": now_iso,
                    },
                    timeout=6,
                )
            except requests.RequestException as exc:
                print(f"Supabase memory sync fallback (using SQLite): {exc}")

    def get_long_term_summary(self, session_id: str = "default_session") -> str:
        data = self._get_session_data(session_id)
        global_data = self._get_session_data("global_rules")

        summary_lines = []
        if data.get("user_preferences"):
            summary_lines.append(f"User Preferences: {json.dumps(data['user_preferences'])}")

        global_learnings = global_data.get("learnings", [])
        session_learnings = data.get("learnings", [])

        if global_learnings or session_learnings:
            summary_lines.append("Key Custom Guidelines / Learned Rules (MUST FOLLOW):")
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
                    summary_lines.append(
                        f"  • [{sev}] {title} (Seen {count}x across reviews, reported by {agent})"
                    )
                else:
                    summary_lines.append(f"  • {issue}")

        summary_lines.append(f"Total historical reviews conducted: {data.get('past_reviews_count', 0)}")
        return "\n".join(summary_lines)

    def add_global_rule(self, rule_text: str) -> bool:
        """Add a rule that applies to all users."""
        data = self._get_session_data("global_rules")
        learnings = data.get("learnings", [])
        learnings.append(
            {
                "text": rule_text.strip(),
                "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            }
        )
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

        for item in raw_existing:
            if isinstance(item, dict):
                existing_issues.append(item)
            elif isinstance(item, str):
                parts = item.split(": ", 1)
                agent = parts[0] if len(parts) > 1 else "Reviewer Agent"
                title = parts[1] if len(parts) > 1 else item
                existing_issues.append(
                    {
                        "id": re.sub(r"[^a-z0-9_]", "_", title.lower()),
                        "title": title,
                        "agent": agent,
                        "severity": "MEDIUM",
                        "occurrences": 1,
                        "last_seen": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
                    }
                )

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
                    issue_id = re.sub(r"[^a-z0-9_]", "_", title.lower())

                    matched = False
                    for existing in existing_issues:
                        if (
                            existing.get("id") == issue_id
                            or existing.get("title", "").lower() == title.lower()
                        ):
                            existing["occurrences"] = existing.get("occurrences", 1) + 1
                            existing["last_seen"] = now_str
                            existing["severity"] = sev
                            existing["agent"] = agent_name
                            matched = True
                            break
                    if not matched:
                        existing_issues.append(
                            {
                                "id": issue_id,
                                "title": title,
                                "agent": agent_name,
                                "severity": sev,
                                "occurrences": 1,
                                "last_seen": now_str,
                            }
                        )

        existing_issues.sort(key=lambda x: x.get("occurrences", 1), reverse=True)
        data["recurring_issues"] = existing_issues[:25]
        self._write_session_data(session_id, data)

    def add_learning(self, note: str, session_id: str = "default_session") -> bool:
        """Add a clean, meaningful rule/preference to long-term memory."""
        cleaned_note = self._clean_note(note)
        if not cleaned_note:
            return False

        lowered = cleaned_note.lower()
        for pat in JUNK_NOTE_PATTERNS:
            if re.search(pat, lowered):
                return False

        data = self._get_session_data(session_id)
        learnings = data.get("learnings", [])

        normalized_learnings = []
        for l in learnings:
            if isinstance(l, dict):
                normalized_learnings.append(l)
            elif isinstance(l, str) and l.strip():
                if not any(re.search(pat, l.lower()) for pat in JUNK_NOTE_PATTERNS):
                    normalized_learnings.append(
                        {
                            "text": l.strip(),
                            "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
                        }
                    )

        for existing in normalized_learnings:
            if existing.get("text", "").lower() == cleaned_note.lower():
                existing["timestamp"] = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
                data["learnings"] = normalized_learnings
                self._write_session_data(session_id, data)
                return True

        normalized_learnings.append(
            {
                "text": cleaned_note,
                "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            }
        )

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
            "learnings": [],
        }
        self._write_session_data(session_id, data)

    @staticmethod
    def _clean_note(raw_note: str) -> str:
        note = raw_note.strip()
        note = re.sub(
            r"^(that\s+|to\s+|please\s+|we\s+should\s+|always\s+)",
            "",
            note,
            flags=re.IGNORECASE,
        ).strip()
        if note:
            note = note[0].upper() + note[1:]
        return note

    @staticmethod
    def extract_remember_note(query: str) -> Optional[str]:
        if not query or not query.strip():
            return None
        q = query.strip()
        match = re.search(
            r"\bremember(?:\s+(?:that|to|this|note|always|:)|\b)\s*(.+)",
            q,
            re.IGNORECASE | re.DOTALL,
        )
        if match:
            extracted = match.group(1).strip()
            if len(extracted) >= 3:
                return extracted
        return None

    # ── Short-Term Memory (LangGraph MemorySaver Checkpointer) ────────

    def get_short_term(self, session_id: str) -> List[Dict[str, Any]]:
        config = {"configurable": {"thread_id": session_id}}
        snapshot = self._short_term_graph.get_state(config)
        if snapshot and snapshot.values:
            return list(snapshot.values.get("turns") or [])
        return []

    def add_to_short_term(self, session_id: str, role: str, content: str):
        config = {"configurable": {"thread_id": session_id}}
        self._short_term_graph.invoke(
            {"append_turn": {"role": role, "content": content}, "clear": False},
            config=config,
        )

    def clear_short_term(self, session_id: str):
        config = {"configurable": {"thread_id": session_id}}
        self._short_term_graph.invoke(
            {"append_turn": None, "clear": True},
            config=config,
        )

    def get_full_long_term(self, session_id: str = "default_session") -> Dict[str, Any]:
        """Return the long-term memory dict for the session."""
        return self._get_session_data(session_id)

    def get_global_metrics(self) -> Dict[str, Any]:
        """Return aggregated metrics across all sessions."""
        data = self._read_long_term()
        total_reviews = 0
        total_issues = 0
        total_learnings = 0
        for _, session_data in data.items():
            if isinstance(session_data, dict):
                total_reviews += session_data.get("past_reviews_count", 0)
                total_issues += len(session_data.get("recurring_issues", []))
                total_learnings += len(session_data.get("learnings", []))
        return {
            "past_reviews_count": total_reviews,
            "recurring_issues_count": total_issues,
            "learned_rules_count": total_learnings,
        }

    # ── Review History Methods ────────────────────────────────────────

    def save_review_to_history(
        self, session_id: str, code: str, filename: str, final_report: Any
    ) -> None:
        """Persist a full review record (code + report) to session history."""
        data = self._get_session_data(session_id)
        history: List[Dict[str, Any]] = data.get("review_history", [])

        try:
            report_dict = final_report.model_dump(mode="json")
        except AttributeError:
            try:
                report_dict = final_report.dict()
            except Exception:
                report_dict = {}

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

        history.insert(0, entry)
        data["review_history"] = history[:30]
        self._write_session_data(session_id, data)

    def save_remediation_to_history(
        self, session_id: str, review_id: str, fixed_code: str
    ) -> bool:
        """Attach remediated (fixed) code to an existing review_history entry."""
        data = self._get_session_data(session_id)
        history: List[Dict[str, Any]] = data.get("review_history", [])
        if not history:
            return False

        MAX_CODE = 15_000
        stored_fixed = (
            fixed_code
            if len(fixed_code) <= MAX_CODE
            else fixed_code[:MAX_CODE] + "\n... (truncated)"
        )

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

    def get_review_detail(
        self, session_id: str, review_id: str
    ) -> Optional[Dict[str, Any]]:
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
