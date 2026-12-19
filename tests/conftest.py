import os
import pytest
from dotenv import load_dotenv
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from src.database import Base, get_db
from src.main import app

load_dotenv()

# Point tests to a separate PostgreSQL DB so real hireops_db data stays untouched.
TEST_DATABASE_URL = os.getenv("TEST_DATABASE_URL")
if not TEST_DATABASE_URL:
    raise ValueError("TEST_DATABASE_URL is missing in .env")

test_engine = create_engine(TEST_DATABASE_URL)
TestingSessionLocal = sessionmaker(bind=test_engine, autoflush=False, autocommit=False)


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
        # Context manager triggers FastAPI startup hooks and closes HTTP client resources cleanly.
        with TestClient(app) as test_client:
            yield test_client  # Pause here while the test function runs using test_client.
    finally:
        # Always reset global overrides and drop test tables so the next test starts at 0 rows.
        app.dependency_overrides.clear()
        Base.metadata.drop_all(bind=test_engine)
