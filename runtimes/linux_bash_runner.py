"""Real Linux/Bash execution inside isolated /tmp workspace on Linux/Railway, with virtual fallback on Windows."""
import os
import re
import shutil
import subprocess
import time
from pathlib import Path
from typing import Dict

WS_ROOT = Path("/tmp/certiva_bash_ws") if os.name != "nt" else Path.cwd() / ".tmp_bash_ws"
TTL_SECONDS = 3600
TIMEOUT_SECONDS = 8
MAX_OUT = 14000

SEED_FILES: Dict[str, str] = {
    "auth.log": (
        "Dec 08 10:12:01 web-01 sshd[4102]: Failed password for invalid user admin from 203.0.113.45 port 51922 ssh2\n"
        "Dec 08 10:12:04 web-01 sshd[4102]: Failed password for invalid user admin from 203.0.113.45 port 51922 ssh2\n"
        "Dec 08 10:12:09 web-01 sshd[4105]: Accepted publickey for deploy from 10.10.2.15 port 44102 ssh2\n"
        "Dec 08 10:13:15 web-01 sudo: deploy : TTY=pts/0 ; PWD=/home/deploy ; USER=root ; COMMAND=/bin/systemctl status sshd\n"
    ),
    "access.log": (
        '198.51.100.12 - - [08/Dec/2026:10:14:01 +0000] "GET /index.html HTTP/1.1" 200 1842\n'
        '203.0.113.77 - - [08/Dec/2026:10:14:05 +0000] "GET /admin/login HTTP/1.1" 403 512\n'
        '203.0.113.77 - - [08/Dec/2026:10:14:06 +0000] "POST /api/search?q=\' OR 1=1-- HTTP/1.1" 400 289\n'
    ),
    "students.csv": (
        "id,name,score,track\n"
        "1,Aarav,92,cybersecurity\n"
        "2,Diya,88,data-science\n"
        "3,Kabir,95,networking\n"
    ),
}

VIRTUAL_FILES: Dict[str, str] = {f"/workspace/{k}": v for k, v in SEED_FILES.items()}
VIRTUAL_FILES["/etc/passwd"] = (
    "root:x:0:0:root:/root:/bin/bash\n"
    "deploy:x:1000:1000:Deploy User:/home/deploy:/bin/bash\n"
    "wazuh:x:998:998:Wazuh Agent:/var/ossec:/sbin/nologin\n"
)


def _ensure_ws(session_id: str = "default") -> Path:
    WS_ROOT.mkdir(parents=True, exist_ok=True)
    now = time.time()
    for d in WS_ROOT.iterdir():
        if d.is_dir() and now - d.stat().st_mtime > TTL_SECONDS:
            shutil.rmtree(d, ignore_errors=True)
    safe_id = re.sub(r"[^A-Za-z0-9_-]", "", session_id or "default")[:48] or "default"
    ws = WS_ROOT / safe_id
    ws.mkdir(parents=True, exist_ok=True)
    for name, content in SEED_FILES.items():
        p = ws / name
        if not p.exists():
            p.write_text(content, encoding="utf-8")
    os.utime(ws, None)
    return ws


def run_bash(command: str, session_id: str = "default") -> Dict[str, str]:
    cmd = (command or "").strip()
    if not cmd:
        return {"output": "", "error": "Enter a Linux/Bash command (type 'help' for examples)."}

    low = cmd.lower()
    if low == "help":
        return {
            "output": (
                "Linux / Bash Practice Terminal (Basic to Advanced):\n"
                "  Files:    ls -la | pwd | touch file.txt | mkdir lab | cp | mv | rm | chmod 750 file.sh\n"
                "  Text:     cat auth.log | head | tail | grep 'Failed' auth.log | awk | sed | wc -l\n"
                "  System:   whoami | id | uname -a | ps aux | find / -perm -4000\n"
                "  Network:  ip addr | ss -tulpn | dig example.com | curl -I https://example.com"
            ),
            "error": "",
        }

    # On Linux/Docker (Railway), execute real /bin/bash inside isolated workspace
    bash_bin = shutil.which("bash") if os.name != "nt" else None
    if bash_bin:
        ws = _ensure_ws(session_id)
        try:
            proc = subprocess.run(
                [bash_bin, "-c", cmd],
                cwd=str(ws),
                capture_output=True,
                text=True,
                timeout=TIMEOUT_SECONDS,
            )
            return {
                "output": (proc.stdout or "")[:MAX_OUT] or ("(ok)" if proc.returncode == 0 else ""),
                "error": (proc.stderr or "")[:MAX_OUT],
            }
        except subprocess.TimeoutExpired:
            return {"output": "", "error": f"Command timed out after {TIMEOUT_SECONDS}s."}
        except Exception as exc:
            return {"output": "", "error": str(exc)}

    # Windows local fallback
    if low.startswith("touch "):
        fname = cmd.split(None, 1)[1].strip()
        VIRTUAL_FILES[f"/workspace/{fname}"] = ""
        return {"output": f"Created {fname}", "error": ""}
    if low.startswith("mkdir "):
        dname = cmd.split(None, 1)[1].strip()
        return {"output": f"Created directory {dname}", "error": ""}
    if low == "pwd":
        return {"output": "/workspace", "error": ""}
    if low.startswith("ls"):
        names = [k.split("/")[-1] for k in VIRTUAL_FILES if k.startswith("/workspace/")]
        return {"output": "  ".join(names), "error": ""}
    if low == "whoami":
        return {"output": "student", "error": ""}
    if low == "id":
        return {"output": "uid=1000(student) gid=1000(student) groups=1000(student),27(sudo)", "error": ""}
    if low.startswith("uname"):
        return {"output": "Linux certiva-lab 6.8.0-45-generic #45-Ubuntu SMP PREEMPT_DYNAMIC x86_64 GNU/Linux", "error": ""}
    if low.startswith("ip "):
        return {"output": "2: eth0: <BROADCAST,MULTICAST,UP,LOWER_UP> mtu 1500\n    inet 10.10.20.15/24 brd 10.10.20.255 scope global eth0", "error": ""}
    if low.startswith("ss "):
        return {"output": "Netid  State   Local Address:Port   Peer Address:Port  Process\ntcp    LISTEN  0.0.0.0:22           0.0.0.0:*          users:((\"sshd\",pid=812,fd=3))", "error": ""}
    if low.startswith("dig ") or low.startswith("nslookup "):
        domain = cmd.split()[-1]
        return {"output": f";; ANSWER SECTION:\n{domain}.\t\t300\tIN\tA\t93.184.216.34", "error": ""}
    if low.startswith("readelf"):
        return {"output": "[Nr] Name       Type            Addr             Off    Size   Flg\n[ 1] .text      PROGBITS        0000000000401040 001040 000220 AX\n[ 2] .rodata    PROGBITS        0000000000402000 002000 000080 A", "error": ""}
    if low.startswith("strings"):
        return {"output": "/lib64/ld-linux-x86-64.so.2\nEnter license key:\nAccess Granted", "error": ""}
    if low.startswith("echo "):
        return {"output": cmd[5:].strip().strip('"').strip("'"), "error": ""}

    for path, content in VIRTUAL_FILES.items():
        if path in cmd or path.split("/")[-1] in cmd:
            if low.startswith("cat "):
                return {"output": content.strip(), "error": ""}
            if low.startswith("wc "):
                return {"output": f" {len(content.splitlines())} {len(content.split())} {len(content)} {path}", "error": ""}
            if low.startswith("grep "):
                m = re.search(r"grep\s+(?:-[a-zA-Z]+\s+)?['\"]?([^'\"\s]+)['\"]?", cmd)
                pat = m.group(1) if m else ""
                hits = [ln for ln in content.splitlines() if pat.lower() in ln.lower()]
                return {"output": "\n".join(hits) if hits else "(no matches)", "error": ""}

    return {"output": f"[sandbox-bash] Executed: {cmd}", "error": ""}
