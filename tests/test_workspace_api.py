from fastapi.testclient import TestClient
from product.api.main import app

client = TestClient(app)

def test_workspace_status_and_research_boundary():
    r = client.get("/api/workspace/status")
    assert r.status_code == 200
    body = r.json()
    assert body["workspace"] == "online"
    assert body["research_engine"]["certification"].startswith("not exposed")

def test_workspace_page_served():
    r = client.get("/workspace")
    assert r.status_code == 200
    assert "TriageAssure" in r.text

def test_incident_lifecycle_and_audit():
    created = client.post("/api/workspace/incidents", json={
        "title": "Test suspicious PowerShell execution",
        "source": "pytest",
        "severity": "high",
        "description": "Synthetic test alert for suspicious PowerShell execution and possible lateral movement.",
        "host": "test-host",
        "indicators": ["powershell.exe", "10.0.0.7"]
    })
    assert created.status_code == 200
    iid = created.json()["incident_id"]
    analyzed = client.post(f"/api/workspace/incidents/{iid}/analyze")
    assert analyzed.status_code == 200
    assert analyzed.json()["engine"] == "transparent_demo_baseline"
    assert analyzed.json()["closure_gate"] == "NOT_CERTIFIED"
    run = client.post(f"/api/workspace/incidents/{iid}/agents/run", json={
        "use_llm": False, "question": "Review this synthetic alert"
    })
    assert run.status_code == 200
    assert run.json()["execution"] == "disabled"
    decision = client.post(f"/api/workspace/incidents/{iid}/decision", json={
        "decision": "escalate", "rationale": "Synthetic test case contains suspicious indicators."
    })
    assert decision.status_code == 200
    audit = client.get(f"/api/workspace/incidents/{iid}/audit")
    assert audit.status_code == 200
    assert len(audit.json()["events"]) >= 4
