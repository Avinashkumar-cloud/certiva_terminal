"""Course-aligned CLI runner for Kali Linux, Splunk SPL, ELK, Wazuh, OpenVAS, Nessus, Cloud, OSINT, DFIR & BI."""
import re
from collections import Counter
from typing import Dict, List

SPLUNK_EVENTS: List[Dict[str, str]] = [
    {"index": "security", "sourcetype": "auth", "src_ip": "203.0.113.45", "user": "admin", "action": "failure"},
    {"index": "security", "sourcetype": "auth", "src_ip": "203.0.113.45", "user": "admin", "action": "failure"},
    {"index": "security", "sourcetype": "auth", "src_ip": "203.0.113.45", "user": "root", "action": "failure"},
    {"index": "security", "sourcetype": "auth", "src_ip": "10.10.2.15", "user": "deploy", "action": "success"},
    {"index": "security", "sourcetype": "web", "src_ip": "198.51.100.12", "user": "anon", "action": "200"},
    {"index": "security", "sourcetype": "web", "src_ip": "203.0.113.77", "user": "anon", "action": "403"},
]


def _eval_splunk(cmd: str) -> Dict[str, object]:
    events = list(SPLUNK_EVENTS)
    m_st = re.search(r"sourcetype=([A-Za-z0-9_-]+)", cmd)
    if m_st:
        events = [e for e in events if e["sourcetype"] == m_st.group(1)]
    m_act = re.search(r"action=([A-Za-z0-9_-]+)", cmd)
    if m_act:
        events = [e for e in events if e["action"] == m_act.group(1)]

    m_stats = re.search(r"\|\s*(?:stats\s+count\s+by|top)\s+([A-Za-z0-9_]+)", cmd, re.I)
    if m_stats:
        field = m_stats.group(1)
        counts = Counter(e.get(field, "unknown") for e in events)
        rows = [[str(k), v] for k, v in counts.most_common()]
        lines = [f"{field:16s} | count", "-" * 17 + "+" + "-" * 7] + [f"{r[0]:16s} | {r[1]}" for r in rows]
        return {"output": "\n".join(lines), "columns": [field, "count"], "rows": rows}

    rows = [[e["index"], e["sourcetype"], e["src_ip"], e["user"], e["action"]] for e in events]
    lines = ["index    | sourcetype | src_ip        | user   | action", "-" * 56] + [
        f"{e['index']:8s} | {e['sourcetype']:10s} | {e['src_ip']:13s} | {e['user']:6s} | {e['action']}" for e in events
    ]
    return {"output": "\n".join(lines), "columns": ["index", "sourcetype", "src_ip", "user", "action"], "rows": rows}


def run_tools_cli(command: str) -> Dict[str, str]:
    cmd = (command or "").strip()
    if not cmd:
        return {"output": "", "error": "Enter a tool command (type 'help' for supported tools)."}

    low = cmd.lower()
    if low == "help":
        return {
            "output": (
                "Supported All-Course Practice CLIs:\n"
                "  Kali / Offensive: nmap -sV 10.10.20.15 | tshark -r sample.pcap | hydra | sqlmap | nikto | gobuster | msfconsole | spiderfoot | vol\n"
                "  Splunk SPL / ELK: index=security sourcetype=auth | stats count by src_ip | GET logs-*/_search | curl localhost:9200/_cluster/health\n"
                "  Blue Team & VM:   wazuh-logtest | suricata -T | snort -T | gvm-check-setup | systemctl status nessusd | ausearch\n"
                "  Cisco / Net:      show ip route | show access-lists | show vlan brief | dig TXT _dmarc.example.com\n"
                "  Cloud & AI Sec:   aws sts get-caller-identity | kubectl get pods | docker ps | garak | langfuse\n"
                "  BI Modeling:      CALCULATE(SUM(Sales[Amount])) | {FIXED [Region] : SUM([Sales])}"
            ),
            "error": "",
        }
    if "index=" in low or "| stats" in low or "| top" in low or "sourcetype=" in low:
        res = _eval_splunk(cmd)
        return {"output": res["output"], "error": "", "columns": res["columns"], "rows": res["rows"]}
    if "_cluster/health" in low or "_ilm/policy" in low or "logs-*/_search" in low or "event.category:" in low or "grok {" in low:
        return {
            "output": '{\n  "cluster_name": "certiva-soc-elk",\n  "status": "green",\n  "number_of_nodes": 3,\n  "hits_matched": 4,\n  "ecs_version": "8.11"\n}',
            "error": "",
        }
    if low.startswith(("gvm-check-setup", "greenbone-feed-sync")):
        return {"output": "Greenbone Vulnerability Manager (gvmd) OK | ospd-openvas OK | NVT feed synced (2026-12-08).", "error": ""}
    if "nessusd" in low:
        return {"output": "● nessusd.service - Tenable Nessus Vulnerability Scanner\n   Loaded: loaded\n   Active: active (running) | Safe Checks: Enabled", "error": ""}
    if low.startswith("nmap"):
        if "-sn" in low:
            return {"output": "Starting Nmap 7.95 [Authorized Lab]\nNmap scan report for 10.10.20.1 (0.002s)\nNmap scan report for 10.10.20.15 (0.003s)\nNmap scan report for 10.10.20.50 (0.004s)\nNmap done: 256 IP addresses (3 hosts up) scanned in 1.12 seconds", "error": ""}
        if "--script" in low or "-a" in low.split() or "-o" in low.split():
            return {
                "output": (
                    "Starting Nmap 7.95 [Authorized Lab Target - Advanced Scan]\n"
                    "Nmap scan report for 10.10.20.15\n"
                    "PORT    STATE SERVICE  VERSION\n"
                    "22/tcp  open  ssh      OpenSSH 9.6p1 Ubuntu\n"
                    "| ssh-hostkey: 256 SHA256:x9kL... (ED25519)\n"
                    "443/tcp open  ssl/http nginx 1.24.0\n"
                    "|_http-server-header: nginx/1.24.0\n"
                    "| ssl-cert: Subject: commonName=lab.certiva.local\n"
                    "OS details: Linux 6.8 (Ubuntu 24.04)\n"
                    "Nmap done: 1 IP address (1 host up) scanned in 1.84 seconds"
                ),
                "error": "",
            }
        return {
            "output": (
                "Starting Nmap 7.95 ( https://nmap.org ) [Authorized Lab Target]\n"
                "Nmap scan report for 10.10.20.15\n"
                "PORT    STATE SERVICE  VERSION\n"
                "22/tcp  open  ssh      OpenSSH 9.6p1 Ubuntu\n"
                "443/tcp open  ssl/http nginx 1.24.0\n"
                "Nmap done: 1 IP address (1 host up) scanned in 0.42 seconds"
            ),
            "error": "",
            "columns": ["Host", "Port/Proto", "State", "Service", "Version"],
            "rows": [
                ["10.10.20.15", "22/tcp", "open", "ssh", "OpenSSH 9.6p1 Ubuntu"],
                ["10.10.20.15", "443/tcp", "open", "ssl/http", "nginx 1.24.0"],
            ],
        }
    if low.startswith(("tshark", "wireshark", "capinfos")):
        if low.startswith("capinfos"):
            return {"output": "File name: sample.pcap\nNumber of packets: 1,420\nFile size: 214 kB\nAverage packet rate: 48.2 packets/sec", "error": ""}
        if "-z conv" in low or "-z io,stat" in low:
            return {"output": "================================================================================\nTCP Conversations\n10.10.20.15:51200 <-> 93.184.216.34:443   Frames: 18   Bytes: 4,820\n10.10.20.15:51204 <-> 10.10.1.53:53       Frames: 4    Bytes: 312\n================================================================================", "error": ""}
        if "-t fields" in low:
            return {"output": "10.10.20.15\tapi.certiva.lab\t93.184.216.34\n10.10.20.15\tauth.certiva.lab\t10.10.1.20", "error": ""}
        if "tcp.flags.syn" in low:
            return {"output": "  3 0.004810 10.10.20.15 -> 93.184.216.34 TCP 51200 -> 443 [SYN] Seq=0 Win=64240\n  4 0.012105 93.184.216.34 -> 10.10.20.15 TCP 443 -> 51200 [SYN, ACK] Seq=0 Ack=1", "error": ""}
        return {
            "output": (
                "  1 0.000000 10.10.20.15 -> 10.10.1.53   DNS  Standard query 0x1a2b A api.certiva.lab\n"
                "  2 0.002140 10.10.1.53  -> 10.10.20.15  DNS  Standard query response A 93.184.216.34\n"
                "  3 0.004810 10.10.20.15 -> 93.184.216.34 TCP 51200 -> 443 [SYN]"
            ),
            "error": "",
            "columns": ["No.", "Time", "Source", "Destination", "Protocol", "Info"],
            "rows": [
                [1, "0.000000", "10.10.20.15", "10.10.1.53", "DNS", "Standard query A api.certiva.lab"],
                [2, "0.002140", "10.10.1.53", "10.10.20.15", "DNS", "Response A 93.184.216.34"],
                [3, "0.004810", "10.10.20.15", "93.184.216.34", "TCP", "51200 -> 443 [SYN]"],
            ],
        }
    if low.startswith(("dig ", "nslookup ", "whois ", "theharvester")):
        return {"output": f'[OSINT/DNS Lab] Query: {cmd}\nResult: "v=DMARC1; p=reject; rua=mailto:dmarc@certiva.lab" (SPF/DKIM aligned)', "error": ""}
    if low.startswith(("hydra", "john", "hashcat")):
        return {"output": "[Lab Simulation] Credential audit completed against authorized synthetic hash/target. 1 weak test credential flagged.", "error": ""}
    if low.startswith(("sqlmap", "nikto", "gobuster", "dirb", "ffuf")):
        return {"output": "[Lab Simulation] Web enumeration completed against isolated lab target http://127.0.0.1:8080/lab. Found /health (200), /api/execute (200).", "error": ""}
    if low.startswith(("msfconsole", "use ", "search ")):
        return {"output": "msf6 > [Authorized Lab] Module loaded. Use 'check' to verify target safely.", "error": ""}
    if low.startswith("spiderfoot"):
        return {
            "output": "[*] SpiderFoot OSINT scan initialized for certiva-tech.local (DNS, WHOIS, Certs): 4 synthetic records collected.",
            "error": "",
            "columns": ["Entity Type", "Value", "Module", "Risk"],
            "rows": [
                ["DOMAIN_NAME", "certiva-tech.local", "sfp_dnsresolve", "Info"],
                ["IP_ADDRESS", "10.10.20.15", "sfp_dnsresolve", "Info"],
                ["SSL_CERTIFICATE", "CN=lab.certiva.local", "sfp_sslcert", "Low"],
                ["EMAILADDR", "admin@certiva-tech.local", "sfp_whois", "Medium"],
            ],
        }
    if low.startswith(("vol", "volatility")):
        return {"output": "PID   PPID  ImageFileName     Offset(V)\n4     0     System            0xfa80018a2040\n644   512   lsass.exe         0xfa8002b19880", "error": ""}
    if low.startswith(("ausearch", "sudo -l", "find / -perm")):
        return {"output": "[PrivEsc Audit] Scanned auditd events & SUID binaries: 0 unapproved writable root scripts.", "error": ""}
    if "wazuh-logtest" in low or "wazuh" in low:
        return {
            "output": (
                "**Phase 1: Completed pre-decoding.\n"
                "   full event: 'Dec 08 10:12:01 web-01 sshd[4102]: Failed password for invalid user admin from 203.0.113.45'\n"
                "**Phase 2: Completed decoding.\n"
                "   name: 'sshd'\n   srcip: '203.0.113.45'\n   dstuser: 'admin'\n"
                "**Phase 3: Completed filtering (rules).\n"
                "   id: '5710'  level: '5'  description: 'sshd: Attempt to login using a non-existent user'"
            ),
            "error": "",
        }
    if low.startswith("suricata"):
        return {"output": "Notice: suricata: Configuration provided was silently validated (0 errors).", "error": ""}
    if low.startswith("snort"):
        return {"output": "Snort successfully validated the configuration! (124 rules loaded)", "error": ""}
    if low.startswith(("opnsense", "pfctl")):
        return {
            "output": "OPNsense Packet Filter (pf) Active Ruleset:\npass in quick on vtnet0 proto tcp to 192.168.50.10 port 443\nblock drop in log quick on wan from any to any",
            "error": "",
            "columns": ["Action", "Interface", "Proto", "Destination", "Port", "Log"],
            "rows": [
                ["PASS", "DMZ (vtnet0)", "TCP", "192.168.50.10", "443", "No"],
                ["BLOCK", "WAN (em0)", "ANY", "ANY", "ANY", "Yes"],
            ],
        }
    if low.startswith("show ip route"):
        return {
            "output": "Codes: C - connected, S - static, O - OSPF\nC    10.10.20.0/24 is directly connected, GigabitEthernet0/0\nO    192.168.50.0/24 [110/2] via 10.10.20.1, 00:14:22, GigabitEthernet0/0",
            "error": "",
            "columns": ["Code", "Network", "Next Hop / AD", "Interface"],
            "rows": [
                ["C", "10.10.20.0/24", "Directly Connected", "GigabitEthernet0/0"],
                ["O", "192.168.50.0/24", "[110/2] via 10.10.20.1", "GigabitEthernet0/0"],
            ],
        }
    if low.startswith("show access-lists"):
        return {"output": "Extended IP access list 110\n    10 permit tcp any host 192.168.50.10 eq 443 (42 matches)\n    20 deny ip any 192.168.50.0 0.0.0.255 log (7 matches)", "error": ""}
    if low.startswith("show vlan"):
        return {"output": "VLAN Name                             Status    Ports\n1    default                          active    Gi0/1\n10   FINANCE                          active    Gi0/2, Gi0/3\n20   DMZ_WEB                          active    Gi0/4", "error": ""}
    if low.startswith(("aws ", "az ", "gcloud ", "kubectl ", "docker ", "terraform ")):
        return {"output": f"[Cloud/DevOps Sandbox] Executed: {cmd}\nStatus: Verified against isolated lab environment (0 drift).", "error": ""}
    if low.startswith(("garak", "langfuse")):
        return {"output": f"[AI Security Telemetry] Executed: {cmd}\nGuardrail status: 0 prompt-injection bypasses detected in staging probes.", "error": ""}
    if "calculate(" in low or "{fixed" in low or "sumx(" in low:
        return {"output": f"[BI Expression Evaluated] {cmd}\nResult Preview: Region=North ($412,500) | Region=South ($298,100) | YoY +14.2%", "error": ""}

    return {"output": f"[sandbox-cli] Executed: {cmd}", "error": ""}
