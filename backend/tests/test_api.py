import os
import tempfile

os.environ["DATABASE_URL"] = f"sqlite:///{tempfile.mkdtemp()}/test.db"
os.environ["AI_PROVIDER"] = "rule"

import pytest
from fastapi.testclient import TestClient

from app.database import Base, engine
from app.main import app


@pytest.fixture(scope="module")
def client():
    Base.metadata.drop_all(bind=engine)
    Base.metadata.create_all(bind=engine)
    with TestClient(app) as c:
        yield c


def test_health(client):
    r = client.get("/health")
    assert r.status_code == 200
    assert r.json()["status"] == "ok"


def test_register_login(client):
    r = client.post("/api/v1/auth/register", json={
        "email": "alice@example.com",
        "password": "password123",
        "full_name": "Alice",
    })
    assert r.status_code == 201
    token = r.json()["access_token"]
    assert token

    r = client.post("/api/v1/auth/login", json={
        "email": "alice@example.com",
        "password": "password123",
    })
    assert r.status_code == 200

    r = client.post("/api/v1/auth/login", json={
        "email": "alice@example.com",
        "password": "wrong-password",
    })
    assert r.status_code == 401


def test_project_and_discussion_flow(client):
    r = client.post("/api/v1/auth/login", json={
        "email": "alice@example.com", "password": "password123",
    })
    headers = {"Authorization": f"Bearer {r.json()['access_token']}"}

    r = client.post("/api/v1/projects", json={"name": "Alpha", "description": "d"},
                    headers=headers)
    assert r.status_code == 201
    project_id = r.json()["id"]

    r = client.get("/api/v1/projects", headers=headers)
    assert r.status_code == 200
    assert len(r.json()) == 1

    r = client.post(f"/api/v1/projects/{project_id}/discussions", headers=headers, json={
        "title": "Firmware",
        "body": ("We can't complete certification until the new firmware arrives. "
                 "Rahul will coordinate with Samsung and get it by Friday."),
    })
    assert r.status_code == 201
    discussion_id = r.json()["id"]

    r = client.post(f"/api/v1/discussions/{discussion_id}/analyze", headers=headers)
    assert r.status_code == 200
    assert r.json()["created"] >= 1

    r = client.get(f"/api/v1/discussions/{discussion_id}/intelligence", headers=headers)
    assert r.status_code == 200
    items = r.json()
    types = {i["item_type"] for i in items}
    assert "risk" in types
    assert "action" in types
    assert "dependency" in types

    item = next(i for i in items if i["item_type"] == "action")
    assert item["owner"].lower() == "rahul" or item["owner"] != ""

    r = client.post(f"/api/v1/intelligence/{item['id']}/confirm",
                    json={"status": "confirmed"}, headers=headers)
    assert r.status_code == 200
    assert r.json()["status"] == "confirmed"


def test_dashboard(client):
    r = client.post("/api/v1/auth/login", json={
        "email": "alice@example.com", "password": "password123",
    })
    headers = {"Authorization": f"Bearer {r.json()['access_token']}"}
    project_id = client.get("/api/v1/projects", headers=headers).json()[0]["id"]

    r = client.get(f"/api/v1/dashboard/projects/{project_id}", headers=headers)
    assert r.status_code == 200
    data = r.json()
    assert data["health"]["open_actions"] >= 1
    assert isinstance(data["action_center"], list)


def test_access_control(client):
    r = client.post("/api/v1/auth/register", json={
        "email": "mallory@example.com",
        "password": "password123",
        "full_name": "Mallory",
    })
    headers = {"Authorization": f"Bearer {r.json()['access_token']}"}
    r = client.post("/api/v1/projects", json={"name": "Other"}, headers=headers)
    other = r.json()["id"]
    # Alice cannot access Mallory's project
    r = client.post("/api/v1/auth/login", json={
        "email": "alice@example.com", "password": "password123",
    })
    alice_headers = {"Authorization": f"Bearer {r.json()['access_token']}"}
    r = client.get(f"/api/v1/projects/{other}", headers=alice_headers)
    assert r.status_code == 403


def test_comments_and_tags(client):
    r = client.post("/api/v1/auth/login", json={
        "email": "alice@example.com", "password": "password123",
    })
    headers = {"Authorization": f"Bearer {r.json()['access_token']}"}
    project_id = client.get("/api/v1/projects", headers=headers).json()[0]["id"]

    r = client.post(f"/api/v1/projects/{project_id}/discussions", headers=headers, json={
        "title": "Tagged discussion",
        "body": "Let's tag this one.",
        "tags": ["alpha", "beta", "alpha"],
    })
    assert r.status_code == 201
    discussion_id = r.json()["id"]
    assert sorted(r.json()["tags"]) == ["alpha", "beta"]

    r = client.post(f"/api/v1/discussions/{discussion_id}/comments", headers=headers, json={
        "body": "First comment",
    })
    assert r.status_code == 201
    assert r.json()["author_name"] == "Alice"

    r = client.get(f"/api/v1/discussions/{discussion_id}", headers=headers)
    assert r.status_code == 200
    assert len(r.json()["comments"]) == 1
    assert r.json()["comments"][0]["body"] == "First comment"

    r = client.get(f"/api/v1/projects/{project_id}/tags", headers=headers)
    assert r.status_code == 200
    names = {t["name"] for t in r.json()}
    assert {"alpha", "beta"} <= names


def test_search_and_knowledge(client):
    r = client.post("/api/v1/auth/login", json={
        "email": "alice@example.com", "password": "password123",
    })
    headers = {"Authorization": f"Bearer {r.json()['access_token']}"}
    project_id = client.get("/api/v1/projects", headers=headers).json()[0]["id"]
    client.post(f"/api/v1/projects/{project_id}/discussions", headers=headers, json={
        "title": "API timeout during certification",
        "body": "The API times out occasionally during certification runs.",
    })

    r = client.get("/api/v1/search?q=timeout certification", headers=headers)
    assert r.status_code == 200
    assert len(r.json()) >= 1

    r = client.get("/api/v1/knowledge/ask?q=why was the release delayed", headers=headers)
    assert r.status_code == 200
    body = r.json()
    assert body["answer"]
    assert isinstance(body["evidence"], list)


def test_alerts_and_audit(client):
    r = client.post("/api/v1/auth/login", json={
        "email": "alice@example.com", "password": "password123",
    })
    headers = {"Authorization": f"Bearer {r.json()['access_token']}"}
    project_id = client.get("/api/v1/projects", headers=headers).json()[0]["id"]

    r = client.get(f"/api/v1/alerts/projects/{project_id}", headers=headers)
    assert r.status_code == 200
    assert isinstance(r.json()["alerts"], list)

    r = client.get("/api/v1/audit/logs", headers=headers)
    assert r.status_code == 200
    assert isinstance(r.json(), list)


def test_github_issues(client):
    r = client.post("/api/v1/auth/login", json={
        "email": "alice@example.com", "password": "password123",
    })
    headers = {"Authorization": f"Bearer {r.json()['access_token']}"}
    r = client.get("/api/v1/github/issues", headers=headers)
    assert r.status_code == 200
    issues = r.json()
    assert len(issues) >= 1
    assert issues[0]["risk_level"] in ("low", "medium", "high")
