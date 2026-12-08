"""PowerShell object-pipeline & Windows security telemetry simulator."""
import json
from typing import Dict


def run_powershell(command: str) -> Dict[str, str]:
    cmd = (command or "").strip()
    if not cmd:
        return {"output": "", "error": "Enter a PowerShell command (type 'help' for examples)."}

    low = cmd.lower()
    if low == "help":
        return {
            "output": (
                "Supported PowerShell Practice Commands:\n"
                "  Get-Process | Where-Object { $_.CPU -gt 10 }\n"
                "  Get-WinEvent -FilterHashtable @{LogName='Security'; ID=4625}\n"
                "  Get-ChildItem HKLM:\\SOFTWARE\\Microsoft\\Windows\\CurrentVersion\\Run\n"
                "  Test-NetConnection 10.10.20.15 -Port 443\n"
                "  whoami /priv"
            ),
            "error": "",
        }
    if "get-process" in low:
        procs = [
            {"Name": "lsass", "Id": 644, "CPU": 14.2},
            {"Name": "powershell", "Id": 4120, "CPU": 18.7},
            {"Name": "svchost", "Id": 1024, "CPU": 3.1},
        ]
        if "convertto-json" in low:
            return {"output": json.dumps(procs, indent=2), "error": ""}
        lines = ["Name        Id    CPU", "----        --    ---"] + [f"{p['Name']:11s} {p['Id']:<5d} {p['CPU']}" for p in procs]
        return {"output": "\n".join(lines), "error": ""}
    if "get-winevent" in low:
        return {
            "output": (
                "TimeCreated          Id    LevelDisplayName  Message\n"
                "-----------          --    ----------------  -------\n"
                "2026-12-08 10:12:04  4625  Information       An account failed to log on (User: admin, SrcIP: 203.0.113.45)"
            ),
            "error": "",
        }
    if "get-childitem" in low or "hklm:" in low:
        return {
            "output": "Hive: HKEY_LOCAL_MACHINE\\SOFTWARE\\Microsoft\\Windows\\CurrentVersion\\Run\nName           Value\n----           -----\nSecurityAgent  \"C:\\Program Files\\Wazuh\\wazuh-agent.exe\"",
            "error": "",
        }
    if "get-service" in low:
        return {"output": "Status   Name               DisplayName\n------   ----               -----------\nRunning  WazuhSvc           Wazuh Agent\nRunning  EventLog           Windows Event Log\nStopped  Spooler            Print Spooler", "error": ""}
    if "get-nettcpconnection" in low:
        return {"output": "LocalAddress  LocalPort  RemoteAddress   RemotePort  State       OwningProcess\n------------  ---------  -------------   ----------  -----       -------------\n0.0.0.0       443        0.0.0.0         0           Listen      1024\n10.10.20.15   51200      93.184.216.34   443         Established 4120", "error": ""}
    if "get-ciminstance" in low or "win32_process" in low:
        return {"output": "ProcessId : 4120\nName      : powershell.exe\nCommandLine : powershell.exe -NoProfile -ExecutionPolicy Bypass -File audit.ps1", "error": ""}
    if "get-filehash" in low:
        return {"output": "Algorithm       Hash                                                                   Path\n---------       ----                                                                   ----\nSHA256          E3B0C44298FC1C149AFBF4C8996FB92427AE41E4649B934CA495991B7852B855       C:\\lab\\sample.exe", "error": ""}
    if "test-netconnection" in low:
        return {"output": "ComputerName     : 10.10.20.15\nRemotePort       : 443\nTcpTestSucceeded : True", "error": ""}
    if "whoami /priv" in low:
        return {"output": "PRIVILEGE INFORMATION\nPrivilege Name                Description                          State\n============================= ==================================== ========\nSeChangeNotifyPrivilege       Bypass traverse checking             Enabled", "error": ""}

    return {"output": f"[sandbox-pwsh] Executed: {cmd}", "error": ""}
