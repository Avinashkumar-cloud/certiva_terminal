"""Safe sandboxed Linux/Bash CLI & pipeline simulator for course practice."""
import re
from typing import Dict

VIRTUAL_FILES: Dict[str, str] = {
    "/workspace/auth.log": (
        "Dec 08 10:12:01 web-01 sshd[4102]: Failed password for invalid user admin from 203.0.113.45 port 51922 ssh2\n"
        "Dec 08 10:12:04 web-01 sshd[4102]: Failed password for invalid user admin from 203.0.113.45 port 51922 ssh2\n"
        "Dec 08 10:12:09 web-01 sshd[4105]: Accepted publickey for deploy from 10.10.2.15 port 44102 ssh2\n"
        "Dec 08 10:13:15 web-01 sudo: deploy : TTY=pts/0 ; PWD=/home/deploy ; USER=root ; COMMAND=/bin/systemctl status sshd\n"
    ),
    "/workspace/access.log": (
        '198.51.100.12 - - [08/Dec/2026:10:14:01 +0000] "GET /index.html HTTP/1.1" 200 1842\n'
        '203.0.113.77 - - [08/Dec/2026:10:14:05 +0000] "GET /admin/login HTTP/1.1" 403 512\n'
        '203.0.113.77 - - [08/Dec/2026:10:14:06 +0000] "POST /api/search?q=\' OR 1=1-- HTTP/1.1" 400 289\n'
    ),
    "/workspace/students.csv": (
        "id,name,score,track\n"
        "1,Aarav,92,cybersecurity\n"
        "2,Diya,88,data-science\n"
        "3,Kabir,95,networking\n"
    ),
    "/etc/passwd": (
        "root:x:0:0:root:/root:/bin/bash\n"
        "deploy:x:1000:1000:Deploy User:/home/deploy:/bin/bash\n"
        "wazuh:x:998:998:Wazuh Agent:/var/ossec:/sbin/nologin\n"
    ),
}


def run_bash(command: str) -> Dict[str, str]:
    cmd = (command or "").strip()
    if not cmd:
        return {"output": "", "error": "Enter a Linux/Bash command (type 'help' for examples)."}

    low = cmd.lower()
    if low == "help":
        return {
            "output": (
                "Supported Linux/Bash Practice Commands:\n"
                "  pwd | ls | whoami | id | uname -a\n"
                "  cat /workspace/auth.log | head | tail\n"
                "  grep 'Failed' /workspace/auth.log\n"
                "  awk -F: '$3 >= 1000 {print $1}' /etc/passwd\n"
                "  ip addr | ss -tulpn | dig example.com\n"
                "  readelf -S sample.elf | strings sample.bin"
            ),
            "error": "",
        }
    if low == "pwd":
        return {"output": "/workspace", "error": ""}
    if low.startswith("ls"):
        return {"output": "auth.log  access.log  students.csv", "error": ""}
    if low == "whoami":
        return {"output": "student", "error": ""}
    if low == "id":
        return {"output": "uid=1000(student) gid=1000(student) groups=1000(student),27(sudo)", "error": ""}
    if low.startswith("uname"):
        return {"output": "Linux certiva-lab 6.8.0-45-generic #45-Ubuntu SMP PREEMPT_DYNAMIC x86_64 GNU/Linux", "error": ""}
    if low.startswith("ip "):
        return {"output": "2: eth0: <BROADCAST,MULTICAST,UP,LOWER_UP> mtu 1500\n    inet 10.10.20.15/24 brd 10.10.20.255 scope global eth0", "error": ""}
    if low.startswith("ss "):
        return {"output": "Netid  State   Local Address:Port   Peer Address:Port  Process\ntcp    LISTEN  0.0.0.0:22           0.0.0.0:*          users:((\"sshd\",pid=812,fd=3))\ntcp    LISTEN  127.0.0.1:8080       0.0.0.0:*          users:((\"uvicorn\",pid=901,fd=5))", "error": ""}
    if low.startswith("dig ") or low.startswith("nslookup "):
        domain = cmd.split()[-1]
        return {"output": f";; ANSWER SECTION:\n{domain}.\t\t300\tIN\tA\t93.184.216.34", "error": ""}
    if low.startswith("readelf"):
        return {"output": "[Nr] Name       Type            Addr             Off    Size   Flg\n[ 1] .text      PROGBITS        0000000000401040 001040 000220 AX\n[ 2] .rodata    PROGBITS        0000000000402000 002000 000080 A\n[ 3] .data      PROGBITS        0000000000404000 003000 000020 WA\n[ 4] .bss       NOBITS          0000000000404020 003020 000040 WA", "error": ""}
    if low.startswith("strings"):
        return {"output": "/lib64/ld-linux-x86-64.so.2\nEnter license key:\nAccess Granted\nhttp://10.10.14.2/telemetry", "error": ""}
    if low.startswith("awk ") and "/etc/passwd" in cmd:
        return {"output": "deploy", "error": ""}
    if low.startswith("echo "):
        return {"output": cmd[5:].strip().strip('"').strip("'"), "error": ""}

    # Handle cat / grep / wc on virtual files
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

    return {"output": f"[sandbox-bash] Executed: {cmd}\n(Tip: type 'help' to see available lab files and commands.)", "error": ""}
