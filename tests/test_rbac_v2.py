ENG_CANDIDATE = {
    "first_name": "Rahul",
    "last_name": "Patil",
    "email": "rahul.eng@hireops.dev",
    "role": "Backend Engineer",
    "department": "Engineering",
}

SALES_CANDIDATE = {
    "first_name": "Neha",
    "last_name": "Kulkarni",
    "email": "neha.sales@hireops.dev",
    "role": "Product Manager",
    "department": "Sales",
}


def test_unauthenticated_requests_return_401(client):
    assert client.get("/auth/me").status_code == 401
    assert client.get("/employees/").status_code == 401
    assert client.get("/candidates/").status_code == 401
    assert client.patch("/tasks/1", json={"is_done": True}).status_code == 401


def test_employees_hr_only_and_duplicate_409(client, hr_headers, eng_manager_headers):
    new_emp = {
        "name": "Sneha Ops",
        "email": "sneha.ops@hireops.dev",
        "password": "securepassword123",
        "role": "MANAGER",
        "department": "Operations",
    }

    assert client.get("/employees/", headers=eng_manager_headers).status_code == 403
    assert client.post("/employees/", json=new_emp, headers=eng_manager_headers).status_code == 403

    create_res = client.post("/employees/", json=new_emp, headers=hr_headers)
    assert create_res.status_code == 201
    assert "password_hash" not in create_res.json()

    assert client.post("/employees/", json=new_emp, headers=hr_headers).status_code == 409

    list_res = client.get("/employees/", headers=hr_headers)
    assert list_res.status_code == 200
    assert len(list_res.json()) == 3


def test_manager_list_isolated_to_own_department(client, hr_headers, eng_manager_headers):
    client.post("/candidates/", json=ENG_CANDIDATE, headers=hr_headers)
    client.post("/candidates/", json=SALES_CANDIDATE, headers=hr_headers)

    # Even if MANAGER tries ?department=Sales, backend locks query and total count to own dept.
    res = client.get("/candidates/?department=Sales", headers=eng_manager_headers)
    assert res.status_code == 200
    data = res.json()
    assert data["total"] == 1
    assert [item["department"] for item in data["items"]] == ["Engineering"]


def test_manager_cross_dept_get_candidate_returns_403(client, hr_headers, eng_manager_headers):
    eng_id = client.post("/candidates/", json=ENG_CANDIDATE, headers=hr_headers).json()["id"]
    sales_id = client.post("/candidates/", json=SALES_CANDIDATE, headers=hr_headers).json()["id"]

    assert client.get(f"/candidates/{eng_id}", headers=eng_manager_headers).status_code == 200
    assert client.get(f"/candidates/{sales_id}", headers=eng_manager_headers).status_code == 403


def test_manager_cannot_modify_candidates_returns_403(client, hr_headers, eng_manager_headers):
    eng_id = client.post("/candidates/", json=ENG_CANDIDATE, headers=hr_headers).json()["id"]

    assert client.post("/candidates/", json=SALES_CANDIDATE, headers=eng_manager_headers).status_code == 403
    assert client.patch(
        f"/candidates/{eng_id}", json={"status": "DOCS_PENDING"}, headers=eng_manager_headers
    ).status_code == 403
    assert client.delete(f"/candidates/{eng_id}", headers=eng_manager_headers).status_code == 403


def test_maker_checker_lifecycle_and_409_gates(
    client, hr_headers, eng_manager_headers, sales_manager_headers
):
    cand = client.post("/candidates/", json=ENG_CANDIDATE, headers=hr_headers).json()
    cid = cand["id"]
    task_ids = [task["id"] for task in cand["tasks"]]
    assert len(task_ids) == 3

    # HR cannot tick manager tasks; Sales manager cannot tick Engineering tasks.
    assert client.patch(f"/tasks/{task_ids[0]}", json={"is_done": True}, headers=hr_headers).status_code == 403
    assert client.patch(
        f"/tasks/{task_ids[0]}", json={"is_done": True}, headers=sales_manager_headers
    ).status_code == 403

    # HR cannot mark COMPLETED while any task is still pending.
    blocked = client.patch(f"/candidates/{cid}", json={"status": "COMPLETED"}, headers=hr_headers)
    assert blocked.status_code == 409

    # Tick sets audit fields; untick clears completed_at back to None.
    tick_on = client.patch(f"/tasks/{task_ids[0]}", json={"is_done": True}, headers=eng_manager_headers)
    assert tick_on.status_code == 200
    assert tick_on.json()["updated_by_id"] is not None
    assert tick_on.json()["completed_at"] is not None

    tick_off = client.patch(f"/tasks/{task_ids[0]}", json={"is_done": False}, headers=eng_manager_headers)
    assert tick_off.status_code == 200
    assert tick_off.json()["completed_at"] is None

    # Complete all 3 tasks -> HR marks COMPLETED -> tasks are locked (409).
    for tid in task_ids:
        assert client.patch(f"/tasks/{tid}", json={"is_done": True}, headers=eng_manager_headers).status_code == 200

    completed = client.patch(f"/candidates/{cid}", json={"status": "COMPLETED"}, headers=hr_headers)
    assert completed.status_code == 200
    assert completed.json()["status"] == "COMPLETED"

    locked = client.patch(f"/tasks/{task_ids[0]}", json={"is_done": False}, headers=eng_manager_headers)
    assert locked.status_code == 409


def test_cors_preflight_allows_configured_origin_only(client):
    ok_res = client.options(
        "/candidates/",
        headers={
            "Origin": "http://localhost:5173",
            "Access-Control-Request-Method": "POST",
            "Access-Control-Request-Headers": "authorization, content-type",
        },
    )
    assert ok_res.status_code == 200
    assert ok_res.headers.get("access-control-allow-origin") == "http://localhost:5173"

    evil_res = client.options(
        "/candidates/",
        headers={
            "Origin": "https://evil.com",
            "Access-Control-Request-Method": "POST",
            "Access-Control-Request-Headers": "authorization, content-type",
        },
    )
    assert evil_res.status_code == 400
    assert evil_res.headers.get("access-control-allow-origin") is None
