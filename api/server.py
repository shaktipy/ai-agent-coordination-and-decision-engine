"""
api/server.py — FastAPI Backend Server with Memory and LangGraph integrations
"""

import os
import tempfile
from fastapi import FastAPI, HTTPException, UploadFile, File, Form, Depends, Header
from fastapi.responses import FileResponse, PlainTextResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from typing import Optional

from models.schemas import FinalReviewReport
from agents.orchestrator import MasterOrchestrator
from agents.aggregator import Aggregator
from agents.report_renderer import render_report_to_pdf
from agents.utils.memory_manager import MemoryManager
from api.github_api import get_github_file, normalize_github_repo_url
from agents.remediation import RemediationAgent
from api.auth import (
    get_current_user,
    require_admin,
    is_admin_user,
    extract_bearer_token,
    supabase_login,
    supabase_signup,
    supabase_logout,
)

app = FastAPI(title="Development of Enterprise Workflow Platform with Decision Automation System")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

_LAST_REPORT: Optional[FinalReviewReport] = None
orchestrator = MasterOrchestrator()
aggregator = Aggregator()
memory_manager = MemoryManager()
remediation_agent = RemediationAgent()


class AuthCredentialsRequest(BaseModel):
    email: str
    password: str


@app.post("/api/auth/login")
async def auth_login(req: AuthCredentialsRequest):
    """Authenticate with email and password via Supabase Auth."""
    data = supabase_login(req.email.strip(), req.password)
    user = data.get("user") or {}
    return {
        "access_token": data.get("access_token"),
        "refresh_token": data.get("refresh_token"),
        "token_type": data.get("token_type", "bearer"),
        "user": user,
        "isAdmin": is_admin_user(user),
    }


@app.post("/api/auth/signup")
async def auth_signup(req: AuthCredentialsRequest):
    """Register a new user account via Supabase Auth."""
    data = supabase_signup(req.email.strip(), req.password)
    return {
        "access_token": data.get("access_token"),
        "user": data.get("user") or {},
        "message": "Account created." if data.get("access_token") else "Account created. Please confirm your email.",
    }


@app.post("/api/auth/logout")
async def auth_logout(authorization: Optional[str] = Header(None)):
    """Revoke the current Bearer token session."""
    token = extract_bearer_token(authorization)
    supabase_logout(token)
    return {"status": "success", "message": "Signed out."}


@app.get("/api/auth/me")
async def auth_me(user: dict = Depends(get_current_user)):
    """Return the currently authenticated user's profile from verified JWT."""
    return {
        "id": user.get("id"),
        "email": user.get("email"),
        "isAdmin": is_admin_user(user),
    }


@app.post("/api/auth/verify")
async def auth_verify(user: dict = Depends(get_current_user)):
    """Verify the Bearer JWT and return validity + admin status."""
    return {
        "valid": True,
        "id": user.get("id"),
        "email": user.get("email"),
        "isAdmin": is_admin_user(user),
    }


class ReviewRequest(BaseModel):
    code: str
    filename: Optional[str] = ""
    query: Optional[str] = ""
    session_id: Optional[str] = "default_session"


@app.post("/api/review", response_model=FinalReviewReport)
async def review_code(req: ReviewRequest, user: dict = Depends(get_current_user)):
    global _LAST_REPORT
    try:
        session_id = req.session_id or "default_session"
        query_str = req.query or ""

        # Check if the user is instructing the agent to remember something
        remember_note = MemoryManager.extract_remember_note(query_str)
        if remember_note:
            memory_manager.add_learning(remember_note, session_id)

        # Retrieve memory contexts
        short_term_list = memory_manager.get_short_term(session_id)
        short_term_context = "\n".join([f"{msg['role'].upper()}: {msg['content']}" for msg in short_term_list])
        long_term_context = memory_manager.get_long_term_summary(session_id)

        # Run review via LangGraph workflow
        reports = orchestrator.run_review(
            code=req.code,
            filename=req.filename or "snippet.py",
            query=query_str,
            short_term_context=short_term_context,
            long_term_context=long_term_context
        )
        final_report = aggregator.aggregate(reports)
        _LAST_REPORT = final_report

        # Update memories
        memory_manager.record_review_to_long_term(final_report, session_id)
        memory_manager.save_review_to_history(session_id, req.code, req.filename or "snippet.py", final_report)
        memory_manager.add_to_short_term(session_id, "user", query_str or "Analyze code")
        memory_manager.add_to_short_term(session_id, "assistant", final_report.executive_summary)

        return final_report
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/api/review/upload", response_model=FinalReviewReport)
async def review_upload(
    file: UploadFile = File(...),
    query: Optional[str] = Form(""),
    session_id: Optional[str] = Form("default_session"),
    user: dict = Depends(get_current_user),
):
    global _LAST_REPORT
    try:
        content = await file.read()
        code_str = content.decode("utf-8", errors="replace")
        query_str = query or ""

        remember_note = MemoryManager.extract_remember_note(query_str)
        if remember_note:
            memory_manager.add_learning(remember_note, session_id)

        short_term_list = memory_manager.get_short_term(session_id)
        short_term_context = "\n".join([f"{msg['role'].upper()}: {msg['content']}" for msg in short_term_list])
        long_term_context = memory_manager.get_long_term_summary(session_id)

        reports = orchestrator.run_review(
            code=code_str,
            filename=file.filename,
            query=query_str,
            short_term_context=short_term_context,
            long_term_context=long_term_context
        )
        final_report = aggregator.aggregate(reports)
        _LAST_REPORT = final_report

        memory_manager.record_review_to_long_term(final_report, session_id)
        memory_manager.save_review_to_history(session_id, code_str, file.filename or "uploaded_file", final_report)
        memory_manager.add_to_short_term(session_id, "user", query_str or f"Uploaded {file.filename}")
        memory_manager.add_to_short_term(session_id, "assistant", final_report.executive_summary)

        return final_report
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


class GithubReviewRequest(BaseModel):
    repo_url: str
    file_path: str
    query: Optional[str] = ""
    session_id: Optional[str] = "default_session"

@app.post("/api/github-review", response_model=FinalReviewReport)
async def github_review(req: GithubReviewRequest, user: dict = Depends(get_current_user)):
    global _LAST_REPORT
    try:
        session_id = req.session_id or "default_session"
        query_str = req.query or ""

        remember_note = MemoryManager.extract_remember_note(query_str)
        if remember_note:
            memory_manager.add_learning(remember_note, session_id)

        short_term_list = memory_manager.get_short_term(session_id)
        short_term_context = "\n".join([f"{msg['role'].upper()}: {msg['content']}" for msg in short_term_list])
        long_term_context = memory_manager.get_long_term_summary(session_id)

        # Fetch file from GitHub
        code_str = get_github_file(req.repo_url, req.file_path)

        # We enforce single-file review by just passing it as the code and filename
        reports = orchestrator.run_review(
            code=code_str,
            filename=req.file_path,
            query=query_str,
            short_term_context=short_term_context,
            long_term_context=long_term_context
        )
        final_report = aggregator.aggregate(reports)
        _LAST_REPORT = final_report

        memory_manager.record_review_to_long_term(final_report, session_id)
        memory_manager.save_review_to_history(session_id, code_str, req.file_path or "github_file", final_report)
        memory_manager.add_to_short_term(session_id, "user", query_str or f"GitHub review: {req.file_path}")
        memory_manager.add_to_short_term(session_id, "assistant", final_report.executive_summary)

        return final_report
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


class GithubRepoFilesRequest(BaseModel):
    repo_url: str

@app.post("/api/github-repo-files")
async def github_repo_files(req: GithubRepoFilesRequest, user: dict = Depends(get_current_user)):
    """Fetch the list of reviewable code files from a public GitHub repository."""
    import requests as _req
    ALLOWED_EXTS = {
        '.py', '.js', '.ts', '.jsx', '.tsx', '.java', '.go',
        '.rs', '.cpp', '.c', '.cs', '.php', '.rb', '.kt', '.swift'
    }
    try:
        try:
            owner, repo = normalize_github_repo_url(req.repo_url)
        except ValueError as ve:
            raise HTTPException(status_code=400, detail=str(ve))
        files = []
        branch = "main"
        for br in ["main", "master"]:
            r = _req.get(
                f"https://api.github.com/repos/{owner}/{repo}/git/trees/{br}?recursive=1",
                headers={"Accept": "application/vnd.github.v3+json"},
                timeout=10
            )
            if r.status_code == 200:
                branch = br
                tree = r.json().get("tree", [])
                files = [
                    item["path"] for item in tree
                    if item["type"] == "blob"
                    and any(item["path"].endswith(ext) for ext in ALLOWED_EXTS)
                ]
                break
        if not files:
            raise HTTPException(status_code=404, detail="No reviewable files found or repository not accessible.")
        return {"files": sorted(files), "branch": branch}
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to fetch repo files: {e}")


class GithubRemediateRequest(BaseModel):
    code: str
    findings: list
    categories: list[str]
    session_id: Optional[str] = "default_session"
    review_id: Optional[str] = None

@app.post("/api/github-remediate")
async def github_remediate(req: GithubRemediateRequest, user: dict = Depends(get_current_user)):
    try:
        fixed_code = remediation_agent.remediate(req.code, req.findings, req.categories)
        if req.review_id:
            memory_manager.save_remediation_to_history(
                req.session_id or "default_session",
                req.review_id,
                fixed_code,
            )
        return {"fixed_code": fixed_code}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/api/review/pdf")
async def download_pdf(user: dict = Depends(get_current_user)):
    if _LAST_REPORT is None:
        raise HTTPException(status_code=400, detail="No report generated yet.")
    temp_dir = tempfile.gettempdir()
    pdf_path = os.path.join(temp_dir, f"report_{_LAST_REPORT.report_id}.pdf")
    try:
        render_report_to_pdf(_LAST_REPORT, pdf_path)
        return FileResponse(pdf_path, media_type="application/pdf", filename="code_review_report.pdf")
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"PDF generation failed: {e}")


@app.get("/api/health")
async def health_check():
    """Simple health-check ping endpoint."""
    return {"status": "ok", "service": "Enterprise Workflow Platform"}


@app.get("/api/history")
async def get_history(session_id: str = "default_session", user: dict = Depends(get_current_user)):
    """Return long-term memory summary for the dashboard history tab."""
    try:
        data = memory_manager.get_full_long_term(session_id)
        return JSONResponse(content=data, headers={"Cache-Control": "no-cache, no-store, must-revalidate"})
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Could not read history: {e}")



@app.delete("/api/history")
async def clear_history(session_id: str = "default_session", user: dict = Depends(get_current_user)):
    """Reset long-term memory and recurring issues."""
    try:
        memory_manager.clear_long_term(session_id)
        return {"status": "success", "message": "Memory history successfully cleared."}
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Could not clear history: {e}")


class LearningRequest(BaseModel):
    note: str
    session_id: Optional[str] = "default_session"

@app.post("/api/memory/learnings")
async def add_learning_endpoint(req: LearningRequest, user: dict = Depends(get_current_user)):
    """Add a custom rule/learning directly to long-term memory."""
    if not req.note or not req.note.strip():
        raise HTTPException(status_code=400, detail="Note text cannot be empty.")
    success = memory_manager.add_learning(req.note, req.session_id)
    if success:
        return {"status": "success", "message": f"Added learning rule: '{req.note}'"}
    else:
        raise HTTPException(status_code=400, detail="Learning note is invalid or contains test junk.")


@app.delete("/api/memory/learnings/{index}")
async def remove_learning_endpoint(index: int, session_id: str = "default_session", user: dict = Depends(get_current_user)):
    """Remove a specific learning rule by 0-based index."""
    success = memory_manager.remove_learning(index, session_id)
    if success:
        return {"status": "success", "message": f"Removed learning at index {index}"}
    raise HTTPException(status_code=404, detail=f"Learning at index {index} not found.")


@app.get("/api/metrics")
async def get_metrics(user: dict = Depends(get_current_user)):
    """System operational metrics endpoint."""
    try:
        data = memory_manager.get_global_metrics()
        return {
            "status": "online",
            "active_agents": 4,
            "total_reviews": data.get("past_reviews_count", 0),
            "recurring_issues_count": data.get("recurring_issues_count", 0),
            "learned_rules_count": data.get("learned_rules_count", 0)
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Metrics error: {e}")


@app.get("/metrics", response_class=PlainTextResponse)
async def prometheus_metrics():
    """Prometheus exposition metrics endpoint."""
    try:
        data = memory_manager.get_global_metrics()
        total_reviews = data.get("past_reviews_count", 0)
        recurring_issues = data.get("recurring_issues_count", 0)
        learnings = data.get("learned_rules_count", 0)
        
        lines = [
            "# HELP nexus_total_reviews Total number of code reviews run",
            "# TYPE nexus_total_reviews counter",
            f"nexus_total_reviews {total_reviews}",
            "# HELP nexus_recurring_issues_count Number of recurring issues identified",
            "# TYPE nexus_recurring_issues_count gauge",
            f"nexus_recurring_issues_count {recurring_issues}",
            "# HELP nexus_learned_rules_count Number of learned rules in memory",
            "# TYPE nexus_learned_rules_count gauge",
            f"nexus_learned_rules_count {learnings}",
            "# HELP nexus_active_agents Number of active agents",
            "# TYPE nexus_active_agents gauge",
            "nexus_active_agents 4"
        ]
        return "\n".join(lines) + "\n"
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Metrics generation failed: {e}")



@app.get("/api/agents")
async def get_agents(user: dict = Depends(get_current_user)):
    """Returns list of active specialized agents and their tools."""
    return [
        {
            "id": "security_agent",
            "name": "Security Review Agent",
            "icon": "🔒",
            "focus": "Security vulnerabilities, secrets, and unsafe functions",
            "tools": ["bandit_scan", "secret_pattern_scan", "unsafe_function_scan"]
        },
        {
            "id": "performance_agent",
            "name": "Performance & Complexity Agent",
            "icon": "⚡",
            "focus": "Cyclomatic complexity, maintainability index, nested loops",
            "tools": ["radon_cc", "radon_mi", "nested_loop_depth"]
        },
        {
            "id": "quality_agent",
            "name": "Code Quality Agent",
            "icon": "✨",
            "focus": "PEP8 style conventions, naming standards, code smell detection",
            "tools": ["pylint_scan", "naming_convention_check"]
        },
        {
            "id": "docs_test_agent",
            "name": "Docs & Tests Agent",
            "icon": "📚",
            "focus": "Public docstrings coverage, unit-test presence",
            "tools": ["docstring_coverage", "test_presence_check"]
        }
    ]



from api.rag_engine import rag_engine

class NexusChatRequest(BaseModel):
    message: str

@app.post("/api/nexus/chat")
async def nexus_chat(req: NexusChatRequest, user: dict = Depends(get_current_user)):
    """Endpoint for Nexus Bot RAG chat queries."""
    try:
        query = req.message or ""
        if not query.strip():
            raise HTTPException(status_code=400, detail="Message cannot be empty")
        
        response = rag_engine.answer_question(query)
        return response
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/api/nexus/reload-docs")
async def nexus_reload_docs(user: dict = Depends(require_admin)):
    """Reloads/Re-indexes tool documentation files."""
    try:
        rag_engine.load_documents()
        return {"status": "success", "chunk_count": len(rag_engine.chunks)}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


class NoCacheStaticFiles(StaticFiles):
    async def get_response(self, path: str, scope):
        response = await super().get_response(path, scope)
        response.headers["Cache-Control"] = "no-cache, no-store, must-revalidate"
        response.headers["Pragma"] = "no-cache"
        response.headers["Expires"] = "0"
        return response


# ── Review Session History Endpoints ───────────────────────────────────

@app.get("/api/reviews")
async def list_reviews(session_id: str = "default_session", user: dict = Depends(get_current_user)):
    """Return summary list of past review sessions for the current user."""
    try:
        reviews = memory_manager.get_review_history(session_id)
        return JSONResponse(content=reviews, headers={"Cache-Control": "no-cache, no-store, must-revalidate"})
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Could not fetch reviews: {e}")


@app.get("/api/reviews/{review_id}")
async def get_review_detail(review_id: str, session_id: str = "default_session", user: dict = Depends(get_current_user)):
    """Return the full review detail (code + full report) for a given review_id."""
    try:
        detail = memory_manager.get_review_detail(session_id, review_id)
        if detail is None:
            raise HTTPException(status_code=404, detail=f"Review '{review_id}' not found.")
        return JSONResponse(content=detail, headers={"Cache-Control": "no-cache, no-store, must-revalidate"})
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Could not fetch review detail: {e}")


@app.delete("/api/reviews/{review_id}")
async def delete_review(review_id: str, session_id: str = "default_session", user: dict = Depends(get_current_user)):
    """Delete a specific review from the user's history."""
    try:
        success = memory_manager.delete_review_from_history(session_id, review_id)
        if not success:
            raise HTTPException(status_code=404, detail=f"Review '{review_id}' not found.")
        return {"status": "success", "message": f"Review {review_id} deleted."}
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Could not delete review: {e}")


# ── Admin Dashboard Endpoints ──────────────────────────────────────────

class AdminVerifyRequest(BaseModel):
    email: Optional[str] = None

@app.post("/api/admin/verify")
async def verify_admin(req: Optional[AdminVerifyRequest] = None, user: dict = Depends(get_current_user)):
    """Check if the authenticated user is an admin."""
    return {"isAdmin": is_admin_user(user), "email": user.get("email")}

@app.get("/api/admin/metrics")
async def get_admin_metrics(admin_user: dict = Depends(require_admin)):
    """Return system-wide metrics aggregating all sessions."""
    try:
        metrics = memory_manager.get_global_metrics()
        return metrics
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Could not fetch admin metrics: {e}")

@app.get("/api/admin/sessions")
async def list_admin_sessions(admin_user: dict = Depends(require_admin)):
    """Return a list of all active user sessions and their review counts."""
    try:
        data = memory_manager._read_long_term()
        sessions = []
        for sid, sdata in data.items():
            if sid == "global_rules": continue
            if isinstance(sdata, dict):
                sessions.append({
                    "session_id": sid,
                    "past_reviews_count": sdata.get("past_reviews_count", 0),
                    "recurring_issues_count": len(sdata.get("recurring_issues", [])),
                    "learnings_count": len(sdata.get("learnings", []))
                })
        return sessions
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Could not fetch sessions: {e}")

class GlobalRuleRequest(BaseModel):
    rule: str

@app.get("/api/admin/global-rules")
async def list_global_rules(admin_user: dict = Depends(require_admin)):
    """List all global rules."""
    try:
        data = memory_manager._get_session_data("global_rules")
        return data.get("learnings", [])
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/api/admin/global-rules")
async def add_global_rule(req: GlobalRuleRequest, admin_user: dict = Depends(require_admin)):
    """Add a global rule that applies to all reviews."""
    try:
        memory_manager.add_global_rule(req.rule)
        return {"status": "success", "message": "Global rule added."}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.delete("/api/admin/global-rules/{index}")
async def delete_global_rule(index: int, admin_user: dict = Depends(require_admin)):
    """Delete a global rule by index."""
    try:
        success = memory_manager.delete_global_rule(index)
        if not success:
            raise HTTPException(status_code=404, detail="Rule not found.")
        return {"status": "success"}
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


# Serve the web dashboard
web_path = os.path.join(os.path.dirname(os.path.dirname(__file__)), "web")
if os.path.exists(web_path):
    app.mount("/", NoCacheStaticFiles(directory=web_path, html=True), name="web")

