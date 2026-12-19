# Reusable base payload; tests override specific fields via {**SAMPLE_CANDIDATE, "key": "val"}.
SAMPLE_CANDIDATE = {
    "first_name": "Rahul",
    "middle_name": None,
    "last_name": "Sharma",
    "email": "rahul@hireops.dev",
    "role": "SDE",
    "department": "Engineering",
}


# Pytest automatically injects the 'client' fixture from tests/conftest.py.
def test_health_check(client):
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok", "database": "connected"}


def test_create_candidate_and_duplicate_conflict(client):
    # Verify mode="before" validators trim spaces, convert blank middle_name to None, and lowercase email.
    payload = {
        **SAMPLE_CANDIDATE,
        "first_name": "  rahul ",
        "middle_name": "   ",
        "email": "  RAHUL@HireOps.dev ",
    }
    response = client.post("/candidates/", json=payload)
    assert response.status_code == 201

    data = response.json()
    assert data["id"] == 1
    assert data["first_name"] == "Rahul"
    assert data["middle_name"] is None
    assert data["email"] == "rahul@hireops.dev"
    assert data["status"] == "INVITED"

    # Duplicate email (caught by Postgres UNIQUE -> IntegrityError) must return 409 Conflict.
    dup_response = client.post("/candidates/", json=SAMPLE_CANDIDATE)
    assert dup_response.status_code == 409


def test_get_candidates_and_not_found(client):
    empty_res = client.get("/candidates/")
    assert empty_res.status_code == 200
    assert empty_res.json() == []

    first = client.post("/candidates/", json=SAMPLE_CANDIDATE).json()
    second = client.post(
        "/candidates/",
        json={**SAMPLE_CANDIDATE, "email": "priya@hireops.dev", "first_name": "Priya"},
    ).json()

    # offset=1 skips the first row; limit=1 returns only the second row.
    page = client.get("/candidates/?limit=1&offset=1")
    assert page.status_code == 200
    assert len(page.json()) == 1
    assert page.json()[0]["id"] == second["id"]

    by_id = client.get(f"/candidates/{first['id']}")
    assert by_id.status_code == 200
    assert by_id.json()["email"] == "rahul@hireops.dev"

    missing = client.get("/candidates/999")
    assert missing.status_code == 404


def test_update_and_patch_candidate(client):
    cid = client.post("/candidates/", json=SAMPLE_CANDIDATE).json()["id"]

    # PUT replaces the full record (requires all CandidateUpdate fields including status).
    put_res = client.put(
        f"/candidates/{cid}",
        json={
            **SAMPLE_CANDIDATE,
            "role": "Backend Engineer",
            "status": "DOCS_PENDING",
        },
    )
    assert put_res.status_code == 200
    assert put_res.json()["role"] == "Backend Engineer"
    assert put_res.json()["status"] == "DOCS_PENDING"

    # Partial PATCH updates only sent fields while preserving previously updated role.
    patch_res = client.patch(f"/candidates/{cid}", json={"status": "VERIFYING"})
    assert patch_res.status_code == 200
    assert patch_res.json()["status"] == "VERIFYING"
    assert patch_res.json()["role"] == "Backend Engineer"


def test_delete_candidate_and_not_found(client):
    cid = client.post("/candidates/", json=SAMPLE_CANDIDATE).json()["id"]

    del_res = client.delete(f"/candidates/{cid}")
    assert del_res.status_code == 204

    # Subsequent GET and DELETE on the removed ID must both return 404.
    assert client.get(f"/candidates/{cid}").status_code == 404
    assert client.delete(f"/candidates/{cid}").status_code == 404
