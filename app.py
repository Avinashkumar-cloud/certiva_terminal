"""Standalone FastAPI backend for the Certivva All-in-One Practice Terminal."""
import json
from pathlib import Path
from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import HTMLResponse, JSONResponse
from fastapi.templating import Jinja2Templates
from pydantic import BaseModel

from runtimes.python_runner import run_python
from runtimes.compiled_js_runner import run_javascript, run_c_cpp, run_java
from runtimes.linux_bash_runner import run_bash
from runtimes.powershell_runner import run_powershell
from runtimes.sql_runner import run_sql
from runtimes.tools_cli_runner import run_tools_cli

BASE_DIR = Path(__file__).resolve().parent
templates = Jinja2Templates(directory=str(BASE_DIR / "templates"))
PRACTICES_PATH = BASE_DIR / "course_practices.json"
COURSE_PRACTICES = json.loads(PRACTICES_PATH.read_text(encoding="utf-8")) if PRACTICES_PATH.exists() else []
PRACTICE_BY_SLUG = {c["slug"]: c for c in COURSE_PRACTICES}

app = FastAPI(title="Certivva All-in-One Practice Terminal", version="2.0.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["GET", "POST", "OPTIONS"],
    allow_headers=["*"],
)


class ExecuteRequest(BaseModel):
    mode: str = "python"
    code: str = ""
    command: str = ""
    course: str = ""
    session_id: str = "default"


@app.get("/health")
def health():
    return {"status": "ok", "service": "certiva-terminal", "courses": len(COURSE_PRACTICES)}


@app.get("/api/courses")
def list_courses():
    return JSONResponse(COURSE_PRACTICES)


@app.get("/", response_class=HTMLResponse)
def terminal_home(request: Request, course: str = "", lesson: str = "", mode: str = ""):
    matched = PRACTICE_BY_SLUG.get(course)
    default_mode = mode.lower().strip() if mode else (matched["mode"] if matched else _infer_mode(course))
    return templates.TemplateResponse(
        request,
        "terminal.html",
        {
            "course": course or "general",
            "lesson": lesson or "",
            "default_mode": default_mode,
            "courses": COURSE_PRACTICES,
            "initial_course_json": json.dumps(matched or {}),
        },
    )


@app.post("/api/execute")
def execute_code(payload: ExecuteRequest):
    mode = (payload.mode or "python").lower().strip()
    src = payload.code if payload.code.strip() else payload.command

    if mode == "python":
        return JSONResponse(run_python(src))
    if mode == "javascript":
        return JSONResponse(run_javascript(src))
    if mode == "c":
        return JSONResponse(run_c_cpp(src, is_cpp=False))
    if mode == "cpp":
        return JSONResponse(run_c_cpp(src, is_cpp=True))
    if mode == "java":
        return JSONResponse(run_java(src))
    if mode == "bash":
        return JSONResponse(run_bash(src, session_id=payload.session_id))
    if mode == "powershell":
        return JSONResponse(run_powershell(src))
    if mode == "sql":
        return JSONResponse(run_sql(src, session_id=payload.session_id))
    if mode == "tools":
        return JSONResponse(run_tools_cli(src))
    return JSONResponse({"output": "", "error": f"Unsupported runtime mode: {mode}"}, status_code=400)


def _infer_mode(course_slug: str) -> str:
    s = (course_slug or "").lower()
    if s == "javascript":
        return "javascript"
    if s == "cpp-programming":
        return "cpp"
    if s == "c-programming":
        return "c"
    if s == "java-programming":
        return "java"
    if "powershell" in s or "windows" in s:
        return "powershell"
    if "sql" in s:
        return "sql"
    if any(k in s for k in ("bash", "linux")):
        return "bash"
    if any(k in s for k in ("nmap", "wireshark", "wazuh", "splunk", "suricata", "snort", "ccna", "ccnp", "network", "soc", "elk", "nessus", "openvas", "metasploit")):
        return "tools"
    return "python"
