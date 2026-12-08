"""Unit & API tests for all 9 runtimes and 89-course catalog in Certivva Practice Terminal."""
import sys
from pathlib import Path
from fastapi.testclient import TestClient

sys.path.insert(0, str(Path(__file__).resolve().parent))
from app import app

client = TestClient(app)


def test_health_ui_and_courses():
    r = client.get("/health")
    assert r.status_code == 200
    assert r.json()["status"] == "ok"
    assert r.json()["courses"] == 89

    courses = client.get("/api/courses").json()
    assert len(courses) == 89

    home = client.get("/?course=elk-stack")
    assert home.status_code == 200
    assert "Certivva All-in-One Terminal" in home.text


def test_all_nine_runtimes():
    cases = [
        ("python", "print(6 * 7)", "42"),
        ("javascript", "console.log('js-ok');", "js-ok"),
        ("c", '#include <stdio.h>\nint main(){ printf("c-ok\\n"); return 0; }', "c-ok"),
        ("cpp", '#include <iostream>\nint main(){ std::cout << "cpp-ok" << std::endl; return 0; }', "cpp-ok"),
        ("java", 'public class Main { public static void main(String[] a){ System.out.println("java-ok"); } }', "java-ok"),
        ("bash", "grep 'Failed' /workspace/auth.log", "203.0.113.45"),
        ("powershell", "Test-NetConnection 10.10.20.15 -Port 443", "TcpTestSucceeded : True"),
        ("sql", "SELECT u.email, SUM(o.total) AS total FROM users u JOIN orders o ON o.user_id = u.id GROUP BY u.email;", "aarav@certiva.lab"),
        ("tools", "index=security sourcetype=auth | stats count by src_ip", "203.0.113.45"),
        ("tools", "curl -s http://localhost:9200/_cluster/health?pretty", "certiva-soc-elk"),
        ("tools", "gvm-check-setup", "Greenbone"),
        ("tools", "aws sts get-caller-identity", "Cloud/DevOps Sandbox"),
    ]
    for mode, code, expected in cases:
        res = client.post("/api/execute", json={"mode": mode, "code": code})
        assert res.status_code == 200, f"{mode} failed: {res.text}"
        data = res.json()
        assert expected in data.get("output", ""), f"{mode} output missing {expected}: {data}"
        if mode == "sql":
            assert data.get("columns") == ["email", "total"]
            assert len(data.get("rows", [])) == 2


if __name__ == "__main__":
    test_health_ui_and_courses()
    test_all_nine_runtimes()
    print("All 9 runtimes & 89-course certiva_terminal tests passed!")
