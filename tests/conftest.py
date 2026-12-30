import os
import pytest
from dotenv import load_dotenv
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from src.database import Base, get_db
import src.models  # Ensure all ORM models register on Base.metadata before create_all.
from src.models.employee_model import Employee
from src.security import hash_password
from src.main import app

load_dotenv()

# Point tests to a separate PostgreSQL DB so real hireops_db data stays untouched.
TEST_DATABASE_URL = os.getenv("TEST_DATABASE_URL")
if not TEST_DATABASE_URL:
    raise ValueError("TEST_DATABASE_URL is missing in .env")

test_engine = create_engine(TEST_DATABASE_URL)
TestingSessionLocal = sessionmaker(bind=test_engine, autoflush=False, autocommit=False)

TEST_PASSWORD = "testpassword123"


# Drop-in replacement for src.database.get_db that opens sessions on hireops_test_db.
def override_get_db():
    db = TestingSessionLocal()
    try:
        yield db
    finally:
        db.close()


# Shared pytest fixture (auto-discovered by name 'client' in test_*.py files).
@pytest.fixture
def client():
    # Create clean empty tables before each test runs.
    Base.metadata.create_all(bind=test_engine)

    # FastAPI maps Depends(get_db) -> override_get_db using function object as dict key.
    app.dependency_overrides[get_db] = override_get_db

    try:
        with TestClient(app) as test_client:
            yield test_client
    finally:
        # Always reset global overrides and drop test tables so the next test starts at 0 rows.
        app.dependency_overrides.clear()
        Base.metadata.drop_all(bind=test_engine)


def _create_user_and_get_headers(client, name, email, role, department):
    db = TestingSessionLocal()
    try:
        user = Employee(
            name=name,
            email=email,
            password_hash=hash_password(TEST_PASSWORD),
            role=role,
            department=department,
        )
        db.add(user)
        db.commit()
    finally:
        db.close()

    login_res = client.post(
        "/auth/login",
        data={"username": email, "password": TEST_PASSWORD},
    )
    assert login_res.status_code == 200
    token = login_res.json()["access_token"]
    return {"Authorization": f"Bearer {token}"}


# Each fixture takes 'client' so pytest creates tables and overrides get_db first.
@pytest.fixture
def hr_headers(client):
    return _create_user_and_get_headers(
        client, "Priya HR", "priya.hr@test.dev", "HR_ADMIN", "HR"
    )


@pytest.fixture
def eng_manager_headers(client):
    return _create_user_and_get_headers(
        client, "Rohan Eng", "rohan.eng@test.dev", "MANAGER", "Engineering"
    )


@pytest.fixture
def sales_manager_headers(client):
    return _create_user_and_get_headers(
        client, "Amit Sales", "amit.sales@test.dev", "MANAGER", "Sales"
    )
