from fastapi.testclient import TestClient


def test_register_login_me_and_refresh(client: TestClient) -> None:
    register_response = client.post(
        "/api/v1/auth/register",
        json={
            "email": "patient@example.com",
            "phone": "13800138000",
            "password": "very-secret-password",
            "display_name": "Patient",
        },
    )
    assert register_response.status_code == 201
    user = register_response.json()
    assert user["email"] == "patient@example.com"
    assert user["phone"] == "13800138000"
    assert "password_hash" not in user

    duplicate_response = client.post(
        "/api/v1/auth/register",
        json={
            "email": "patient@example.com",
            "password": "another-secret-password",
        },
    )
    assert duplicate_response.status_code == 409

    login_response = client.post(
        "/api/v1/auth/login",
        json={"account": "patient@example.com", "password": "very-secret-password"},
    )
    assert login_response.status_code == 200
    tokens = login_response.json()
    assert tokens["access_token"]
    assert tokens["refresh_token"]

    me_response = client.get(
        "/api/v1/users/me",
        headers={"Authorization": f"Bearer {tokens['access_token']}"},
    )
    assert me_response.status_code == 200
    assert me_response.json()["id"] == user["id"]

    refresh_response = client.post(
        "/api/v1/auth/refresh",
        json={"refresh_token": tokens["refresh_token"]},
    )
    assert refresh_response.status_code == 200
    assert refresh_response.json()["access_token"]

    bad_refresh_response = client.post(
        "/api/v1/auth/refresh",
        json={"refresh_token": tokens["access_token"]},
    )
    assert bad_refresh_response.status_code == 401

