import uuid
import pytest
from fastapi.testclient import TestClient

def test_register_user(client: TestClient):
    unique_id = uuid.uuid4().hex[:8]
    response = client.post(
        "/api/v1/auth/register",
        json={
            "email": f"user_{unique_id}@example.com",
            "username": f"user_{unique_id}",
            "password": "securepassword123"
        }
    )
    assert response.status_code == 201
    data = response.json()
    assert data["email"] == f"user_{unique_id}@example.com"
    assert data["username"] == f"user_{unique_id}"
    assert "api_key" in data

def test_login_and_get_token(client: TestClient, test_user):
    response = client.post(
        "/api/v1/auth/login",
        json={
            "username_or_email": test_user.username,
            "password": "testpassword123"
        }
    )
    assert response.status_code == 200
    data = response.json()
    assert "access_token" in data
    assert data["token_type"] == "bearer"

    # Test /me endpoint using the token
    token = data["access_token"]
    me_resp = client.get(
        "/api/v1/auth/me",
        headers={"Authorization": f"Bearer {token}"}
    )
    assert me_resp.status_code == 200
    assert me_resp.json()["username"] == test_user.username
