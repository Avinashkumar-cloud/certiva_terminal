"""In-memory SQLite sandbox pre-seeded with realistic relational tables and structured visualization output."""
import sqlite3
from typing import Any, Dict, List

SEED_SQL = """
CREATE TABLE users (id INTEGER PRIMARY KEY, email TEXT UNIQUE NOT NULL, dept TEXT, active INTEGER);
INSERT INTO users VALUES (1, 'aarav@certiva.lab', 'Security', 1), (2, 'diya@certiva.lab', 'Data', 1), (3, 'kabir@certiva.lab', 'Network', 0);

CREATE TABLE orders (id INTEGER PRIMARY KEY, user_id INTEGER, total REAL, created_at TEXT);
INSERT INTO orders VALUES (101, 1, 240.0, '2026-12-01'), (102, 1, 160.0, '2026-12-02'), (103, 2, 410.0, '2026-12-03');

CREATE TABLE audit_logs (id INTEGER PRIMARY KEY, actor_id INTEGER, action TEXT, status_code INTEGER);
INSERT INTO audit_logs VALUES (1, 1, 'LOGIN', 200), (2, 3, 'LOGIN', 403), (3, 2, 'EXPORT', 200), (4, 3, 'ADMIN_PROBE', 403);
"""


def run_sql(query: str) -> Dict[str, Any]:
    q = (query or "").strip()
    if not q:
        return {"output": "", "error": "Enter a SQL query (tables: users, orders, audit_logs).", "columns": [], "rows": []}

    try:
        conn = sqlite3.connect(":memory:")
        conn.executescript(SEED_SQL)
        cur = conn.cursor()
        cur.execute(q)
        if cur.description:
            cols: List[str] = [d[0] for d in cur.description]
            rows: List[List[Any]] = [list(r) for r in cur.fetchall()]
            widths = [max(len(c), *(len(str(r[i])) for r in rows)) if rows else len(c) for i, c in enumerate(cols)]
            header = " | ".join(c.ljust(widths[i]) for i, c in enumerate(cols))
            sep = "-+-".join("-" * widths[i] for i in range(len(cols)))
            body = [" | ".join(str(r[i]).ljust(widths[i]) for i in range(len(cols))) for r in rows]
            out = "\n".join([header, sep] + body) + f"\n\n({len(rows)} row(s))"
            return {"output": out, "error": "", "columns": cols, "rows": rows}
        conn.commit()
        return {"output": f"Query executed successfully. Rows affected: {cur.rowcount}", "error": "", "columns": [], "rows": []}
    except Exception as exc:
        return {"output": "", "error": f"SQL Error: {exc}", "columns": [], "rows": []}
