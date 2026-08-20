import os
import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from fastapi.testclient import TestClient

from app.config import settings
from app.database import Base, get_db, SessionLocal
from app.main import app
from app.models.user import User
from app.models.task import Task
from app.core.security import get_password_hash

@pytest.fixture(scope="session", autouse=True)
def setup_test_environment():
    # Initialize DB
    Base.metadata.create_all(bind=SessionLocal().get_bind())
    yield
    # Cleanup after test suite
    if os.path.exists("./task_engine.db"):
        try:
            pass
        except Exception:
            pass

@pytest.fixture
def db_session():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.rollback()
        db.close()

@pytest.fixture
def client(db_session):
    def override_get_db():
        try:
            yield db_session
        finally:
            pass

    app.dependency_overrides[get_db] = override_get_db
    with TestClient(app) as test_client:
        yield test_client
    app.dependency_overrides.clear()

@pytest.fixture
def test_user(db_session):
    user = db_session.query(User).filter(User.username == "testuser").first()
    if not user:
        user = User(
            email="testuser@example.com",
            username="testuser",
            hashed_password=get_password_hash("testpassword123"),
            api_key="sk_test_api_key_12345",
            is_active=True
        )
        db_session.add(user)
        db_session.commit()
        db_session.refresh(user)
    return user
