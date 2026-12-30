# Reusable base payload; tests override specific fields via {**SAMPLE_CANDIDATE, "key": "val"}.
SAMPLE_CANDIDATE = {
    "first_name": "Rahul",
    "middle_name": None,
    "last_name": "Sharma",
    "email": "rahul@hireops.dev",
    "role": "SDE",
    "department": "Engineering",
}


def test_health_check(client):
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok", "database": "connected"}


def test_create_candidate_and_duplicate_conflict(client, hr_headers):
    # Verify mode="before" validators normalize names/email and 3 default tasks are created atomically.
    payload = {
        **SAMPLE_CANDIDATE,
        "first_name": "  rahul ",
        "middle_name": "   ",
        "email": "  RAHUL@HireOps.dev ",
    }
    response = client.post("/candidates/", json=payload, headers=hr_headers)
    assert response.status_code == 201

    data = response.json()
    assert data["id"] == 1
    assert data["first_name"] == "Rahul"
    assert data["middle_name"] is None
    assert data["email"] == "rahul@hireops.dev"
    assert data["status"] == "INVITED"
    assert data["created_by_id"] is not None
    assert len(data["tasks"]) == 3
    assert all(task["is_done"] is False for task in data["tasks"])

    # Duplicate email (caught by Postgres UNIQUE -> IntegrityError) must return 409 Conflict.
    dup_response = client.post("/candidates/", json=SAMPLE_CANDIDATE, headers=hr_headers)
    assert dup_response.status_code == 409


def test_get_candidates_and_not_found(client, hr_headers):
    empty_res = client.get("/candidates/", headers=hr_headers)
    assert empty_res.status_code == 200
    assert empty_res.json() == {"total": 0, "limit": 10, "offset": 0, "items": []}

    first = client.post("/candidates/", json=SAMPLE_CANDIDATE, headers=hr_headers).json()
    second = client.post(
        "/candidates/",
        json={**SAMPLE_CANDIDATE, "email": "priya@hireops.dev", "first_name": "Priya"},
        headers=hr_headers,
    ).json()

    # offset=1 skips first row; total still reports all 2 matching rows.
    page = client.get("/candidates/?limit=1&offset=1", headers=hr_headers)
    assert page.status_code == 200
    page_data = page.json()
    assert page_data["total"] == 2
    assert page_data["limit"] == 1
    assert page_data["offset"] == 1
    assert len(page_data["items"]) == 1
    assert page_data["items"][0]["id"] == second["id"]

    by_id = client.get(f"/candidates/{first['id']}", headers=hr_headers)
    assert by_id.status_code == 200
    assert by_id.json()["email"] == "rahul@hireops.dev"

    missing = client.get("/candidates/999", headers=hr_headers)
    assert missing.status_code == 404


def test_patch_candidate(client, hr_headers):
    cid = client.post("/candidates/", json=SAMPLE_CANDIDATE, headers=hr_headers).json()["id"]

    # Partial PATCH updates only sent fields while keeping existing fields intact.
    res1 = client.patch(
        f"/candidates/{cid}",
        json={"role": "Backend Engineer", "status": "DOCS_PENDING"},
        headers=hr_headers,
    )
    assert res1.status_code == 200
    assert res1.json()["role"] == "Backend Engineer"
    assert res1.json()["status"] == "DOCS_PENDING"

    res2 = client.patch(f"/candidates/{cid}", json={"status": "VERIFYING"}, headers=hr_headers)
    assert res2.status_code == 200
    assert res2.json()["status"] == "VERIFYING"
    assert res2.json()["role"] == "Backend Engineer"

    assert client.patch("/candidates/999", json={"first_name": "Nope"}, headers=hr_headers).status_code == 404


def test_delete_candidate_and_not_found(client, hr_headers):
    cid = client.post("/candidates/", json=SAMPLE_CANDIDATE, headers=hr_headers).json()["id"]

    del_res = client.delete(f"/candidates/{cid}", headers=hr_headers)
    assert del_res.status_code == 204

    assert client.get(f"/candidates/{cid}", headers=hr_headers).status_code == 404
    assert client.delete(f"/candidates/{cid}", headers=hr_headers).status_code == 404
