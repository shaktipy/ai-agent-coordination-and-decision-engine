"""
api/server.py — FastAPI Backend Server with Memory and LangGraph integrations
"""

import os
import tempfile
from fastapi import FastAPI, HTTPException, UploadFile, File, Form
from fastapi.responses import FileResponse, PlainTextResponse
from fastapi.staticfiles import StaticFiles
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from typing import Optional

from models.schemas import FinalReviewReport
from agents.orchestrator import MasterOrchestrator
from agents.aggregator import Aggregator
from agents.report_renderer import render_report_to_pdf
from agents.utils.memory_manager import MemoryManager
from api.github_mcp import get_github_file
from agents.remediation import RemediationAgent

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


class ReviewRequest(BaseModel):
    code: str
    filename: Optional[str] = ""
    query: Optional[str] = ""
    session_id: Optional[str] = "default_session"


@app.post("/api/review", response_model=FinalReviewReport)
async def review_code(req: ReviewRequest):
    global _LAST_REPORT
    try:
        session_id = req.session_id or "default_session"
        query_str = req.query or ""

        # Check if the user is instructing the agent to remember something
        remember_note = MemoryManager.extract_remember_note(query_str)
        if remember_note:
            memory_manager.add_learning(remember_note)

        # Retrieve memory contexts
        short_term_list = memory_manager.get_short_term(session_id)
        short_term_context = "\n".join([f"{msg['role'].upper()}: {msg['content']}" for msg in short_term_list])
        long_term_context = memory_manager.get_long_term_summary()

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
        memory_manager.record_review_to_long_term(final_report)
        memory_manager.add_to_short_term(session_id, "user", query_str or "Analyze code")
        memory_manager.add_to_short_term(session_id, "assistant", final_report.executive_summary)

        return final_report
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/api/review/upload", response_model=FinalReviewReport)
async def review_upload(
    file: UploadFile = File(...),
    query: Optional[str] = Form(""),
    session_id: Optional[str] = Form("default_session")
):
    global _LAST_REPORT
    try:
        content = await file.read()
        code_str = content.decode("utf-8", errors="replace")
        query_str = query or ""

        remember_note = MemoryManager.extract_remember_note(query_str)
        if remember_note:
            memory_manager.add_learning(remember_note)

        short_term_list = memory_manager.get_short_term(session_id)
        short_term_context = "\n".join([f"{msg['role'].upper()}: {msg['content']}" for msg in short_term_list])
        long_term_context = memory_manager.get_long_term_summary()

        reports = orchestrator.run_review(
            code=code_str,
            filename=file.filename,
            query=query_str,
            short_term_context=short_term_context,
            long_term_context=long_term_context
        )
        final_report = aggregator.aggregate(reports)
        _LAST_REPORT = final_report

        memory_manager.record_review_to_long_term(final_report)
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
async def github_review(req: GithubReviewRequest):
    global _LAST_REPORT
    try:
        # Fetch file from GitHub
        code_str = get_github_file(req.repo_url, req.file_path)
        
        # We enforce single-file review by just passing it as the code and filename
        reports = orchestrator.run_review(
            code=code_str,
            filename=req.file_path,
            query=req.query,
            short_term_context="",
            long_term_context=""
        )
        final_report = aggregator.aggregate(reports)
        _LAST_REPORT = final_report
        
        return final_report
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


class GithubRepoFilesRequest(BaseModel):
    repo_url: str

@app.post("/api/github-repo-files")
async def github_repo_files(req: GithubRepoFilesRequest):
    """Fetch the list of reviewable code files from a public GitHub repository."""
    import requests as _req
    from urllib.parse import urlparse as _urlparse
    ALLOWED_EXTS = {
        '.py', '.js', '.ts', '.jsx', '.tsx', '.java', '.go',
        '.rs', '.cpp', '.c', '.cs', '.php', '.rb', '.kt', '.swift'
    }
    try:
        parts = _urlparse(req.repo_url).path.strip('/').split('/')
        if len(parts) < 2:
            raise HTTPException(status_code=400, detail="Invalid GitHub repository URL")
        owner, repo = parts[0], parts[1]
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

@app.post("/api/github-remediate")
async def github_remediate(req: GithubRemediateRequest):
    try:
        fixed_code = remediation_agent.remediate(req.code, req.findings, req.categories)
        return {"fixed_code": fixed_code}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/api/review/pdf")
async def download_pdf():
    global _LAST_REPORT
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


from fastapi.responses import JSONResponse

@app.get("/api/history")
async def get_history():
    """Return long-term memory summary for the dashboard history tab."""
    try:
        data = memory_manager.get_full_long_term()
        return JSONResponse(content=data, headers={"Cache-Control": "no-cache, no-store, must-revalidate"})
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Could not read history: {e}")



@app.delete("/api/history")
async def clear_history():
    """Reset long-term memory and recurring issues."""
    try:
        memory_manager.clear_long_term()
        return {"status": "success", "message": "Memory history successfully cleared."}
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Could not clear history: {e}")


class LearningRequest(BaseModel):
    note: str

@app.post("/api/memory/learnings")
async def add_learning_endpoint(req: LearningRequest):
    """Add a custom rule/learning directly to long-term memory."""
    if not req.note or not req.note.strip():
        raise HTTPException(status_code=400, detail="Note text cannot be empty.")
    success = memory_manager.add_learning(req.note)
    if success:
        return {"status": "success", "message": f"Added learning rule: '{req.note}'"}
    else:
        raise HTTPException(status_code=400, detail="Learning note is invalid or contains test junk.")


@app.delete("/api/memory/learnings/{index}")
async def remove_learning_endpoint(index: int):
    """Remove a specific learning rule by 0-based index."""
    success = memory_manager.remove_learning(index)
    if success:
        return {"status": "success", "message": f"Removed learning at index {index}"}
    raise HTTPException(status_code=404, detail=f"Learning at index {index} not found.")


@app.get("/api/metrics")
async def get_metrics():
    """System operational metrics endpoint."""
    try:
        data = memory_manager.get_full_long_term()
        return {
            "status": "online",
            "active_agents": 4,
            "total_reviews": data.get("past_reviews_count", 0),
            "recurring_issues_count": len(data.get("recurring_issues", [])),
            "learned_rules_count": len(data.get("learnings", []))
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Metrics error: {e}")


@app.get("/metrics", response_class=PlainTextResponse)
async def prometheus_metrics():
    """Prometheus exposition metrics endpoint."""
    try:
        data = memory_manager.get_full_long_term()
        total_reviews = data.get("past_reviews_count", 0)
        recurring_issues = len(data.get("recurring_issues", []))
        learnings = len(data.get("learnings", []))
        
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
async def get_agents():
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
async def nexus_chat(req: NexusChatRequest):
    """Endpoint for Nexus Bot RAG chat queries."""
    try:
        query = req.message or ""
        if not query.strip():
            raise HTTPException(status_code=400, detail="Message cannot be empty")
        
        response = rag_engine.answer_question(query)
        return response
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/api/nexus/reload-docs")
async def nexus_reload_docs():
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

# Serve the web dashboard
web_path = os.path.join(os.path.dirname(os.path.dirname(__file__)), "web")
if os.path.exists(web_path):
    app.mount("/", NoCacheStaticFiles(directory=web_path, html=True), name="web")

