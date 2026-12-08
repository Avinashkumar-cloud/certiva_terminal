"""Persistent per-session SQLite sandbox with 1-hour automatic cleanup and visualization output."""
import os
import re
import sqlite3
import time
from pathlib import Path
from typing import Any, Dict, List

SQL_DIR = Path("/tmp/certiva_sql") if os.name != "nt" else Path.cwd() / ".tmp_sql_ws"
TTL_SECONDS = 3600

SEED_SQL = """
CREATE TABLE IF NOT EXISTS users (id INTEGER PRIMARY KEY, email TEXT UNIQUE NOT NULL, dept TEXT, active INTEGER);
INSERT OR IGNORE INTO users VALUES (1, 'aarav@certiva.lab', 'Security', 1), (2, 'diya@certiva.lab', 'Data', 1), (3, 'kabir@certiva.lab', 'Network', 0);

CREATE TABLE IF NOT EXISTS orders (id INTEGER PRIMARY KEY, user_id INTEGER, total REAL, created_at TEXT);
INSERT OR IGNORE INTO orders VALUES (101, 1, 240.0, '2026-12-01'), (102, 1, 160.0, '2026-12-02'), (103, 2, 410.0, '2026-12-03');

CREATE TABLE IF NOT EXISTS audit_logs (id INTEGER PRIMARY KEY, actor_id INTEGER, action TEXT, status_code INTEGER);
INSERT OR IGNORE INTO audit_logs VALUES (1, 1, 'LOGIN', 200), (2, 3, 'LOGIN', 403), (3, 2, 'EXPORT', 200), (4, 3, 'ADMIN_PROBE', 403);
"""


def _cleanup_expired() -> None:
    if not SQL_DIR.exists():
        return
    now = time.time()
    for db_file in SQL_DIR.glob("*.db"):
        try:
            if now - db_file.stat().st_mtime > TTL_SECONDS:
                db_file.unlink()
        except Exception:
            pass


def _get_db_path(session_id: str) -> Path:
    SQL_DIR.mkdir(parents=True, exist_ok=True)
    _cleanup_expired()
    safe_id = re.sub(r"[^A-Za-z0-9_-]", "", session_id or "default")[:48] or "default"
    db_path = SQL_DIR / f"{safe_id}.db"
    is_new = not db_path.exists()
    conn = sqlite3.connect(str(db_path))
    if is_new:
        conn.executescript(SEED_SQL)
        conn.commit()
    conn.close()
    os.utime(db_path, None)
    return db_path


def run_sql(query: str, session_id: str = "default") -> Dict[str, Any]:
    q = (query or "").strip()
    if not q:
        return {"output": "", "error": "Enter a SQL query (tables: users, orders, audit_logs).", "columns": [], "rows": []}

    try:
        db_path = _get_db_path(session_id)
        conn = sqlite3.connect(str(db_path))
        cur = conn.cursor()
        stmts = [s.strip() for s in q.split(";") if s.strip()]
        last_cols: List[str] = []
        last_rows: List[List[Any]] = []
        affected = 0
        for stmt in stmts:
            cur.execute(stmt)
            if cur.description:
                last_cols = [d[0] for d in cur.description]
                last_rows = [list(r) for r in cur.fetchall()]
            else:
                affected += cur.rowcount if cur.rowcount >= 0 else 0
        conn.commit()
        conn.close()

        if last_cols:
            widths = [max(len(c), *(len(str(r[i])) for r in last_rows)) if last_rows else len(c) for i, c in enumerate(last_cols)]
            header = " | ".join(c.ljust(widths[i]) for i, c in enumerate(last_cols))
            sep = "-+-".join("-" * widths[i] for i in range(len(last_cols)))
            body = [" | ".join(str(r[i]).ljust(widths[i]) for i in range(len(last_cols))) for r in last_rows]
            out = "\n".join([header, sep] + body) + f"\n\n({len(last_rows)} row(s) | session DB auto-expires in 1h)"
            return {"output": out, "error": "", "columns": last_cols, "rows": last_rows}

        return {"output": f"Query executed successfully. Rows affected: {affected} (session DB auto-expires in 1h)", "error": "", "columns": [], "rows": []}
    except Exception as exc:
        return {"output": "", "error": f"SQL Error: {exc}", "columns": [], "rows": []}
