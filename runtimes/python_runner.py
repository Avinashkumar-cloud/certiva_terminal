"""Isolated Python 3 & Data/ML library execution runner with inline matplotlib plot capture."""
import base64
import subprocess
import sys
import tempfile
from pathlib import Path
from typing import Dict

MAX_OUTPUT_CHARS = 16000
TIMEOUT_SECONDS = 8

PREAMBLE = """import os, sys, io, base64
os.environ.setdefault("MPLBACKEND", "Agg")
"""

POSTAMBLE = """
try:
    import matplotlib.pyplot as _plt
    if _plt.get_fignums():
        _buf = io.BytesIO()
        _plt.savefig(_buf, format="png", bbox_inches="tight", dpi=110)
        _buf.seek(0)
        print("__CERTIVA_PLOT_B64__:" + base64.b64encode(_buf.read()).decode("ascii"))
        _plt.close("all")
except Exception:
    pass
"""


def run_python(code: str) -> Dict[str, str]:
    """Execute Python code in a fresh temp directory with timeout & output cap."""
    src = (code or "").strip()
    if not src:
        return {"output": "", "error": "No Python code provided.", "plot_b64": ""}

    with tempfile.TemporaryDirectory(prefix="cv_py_") as tmpdir:
        script_path = Path(tmpdir) / "main.py"
        script_path.write_text(f"{PREAMBLE}\n{src}\n{POSTAMBLE}", encoding="utf-8")
        try:
            proc = subprocess.run(
                [sys.executable, "-I", str(script_path)],
                cwd=tmpdir,
                capture_output=True,
                text=True,
                timeout=TIMEOUT_SECONDS,
            )
            stdout = proc.stdout or ""
            plot_b64 = ""
            if "__CERTIVA_PLOT_B64__:" in stdout:
                lines = []
                for ln in stdout.splitlines():
                    if ln.startswith("__CERTIVA_PLOT_B64__:"):
                        plot_b64 = ln.split(":", 1)[1].strip()
                    else:
                        lines.append(ln)
                stdout = "\n".join(lines)

            return {
                "output": stdout[:MAX_OUTPUT_CHARS],
                "error": (proc.stderr or "")[:MAX_OUTPUT_CHARS],
                "plot_b64": plot_b64,
            }
        except subprocess.TimeoutExpired:
            return {"output": "", "error": f"Execution timed out after {TIMEOUT_SECONDS}s.", "plot_b64": ""}
        except Exception as exc:
            return {"output": "", "error": str(exc), "plot_b64": ""}
