def test_register_never_leaks_password(client):
    response = client.post(
        "/api/v1/auth/register",
        json={"email": "alice@example.com", "password": "password123"},
    )

    assert response.status_code == 201
    assert response.json()["email"] == "alice@example.com"
    assert "password" not in response.text


def test_duplicate_email_is_rejected(client):
    payload = {"email": "bob@example.com", "password": "password123"}
    client.post("/api/v1/auth/register", json=payload)

    response = client.post("/api/v1/auth/register", json=payload)

    assert response.status_code == 400


def test_short_password_is_rejected(client):
    response = client.post(
        "/api/v1/auth/register",
        json={"email": "carol@example.com", "password": "123"},
    )

    assert response.status_code == 422


def test_invalid_email_is_rejected(client):
    response = client.post(
        "/api/v1/auth/register",
        json={"email": "not-an-email", "password": "password123"},
    )

    assert response.status_code == 422


def test_login_returns_bearer_token(client):
    client.post(
        "/api/v1/auth/register",
        json={"email": "dave@example.com", "password": "password123"},
    )

    response = client.post(
        "/api/v1/auth/login",
        data={"username": "dave@example.com", "password": "password123"},
    )

    assert response.status_code == 200
    body = response.json()
    assert body["token_type"] == "bearer"
    assert body["access_token"]


def test_login_with_wrong_password_fails(client):
    client.post(
        "/api/v1/auth/register",
        json={"email": "dave@example.com", "password": "password123"},
    )

    response = client.post(
        "/api/v1/auth/login",
        data={"username": "dave@example.com", "password": "wrong-password"},
    )

    assert response.status_code == 401


def test_me_requires_token(client):
    assert client.get("/api/v1/auth/me").status_code == 401


def test_me_rejects_garbage_token(client):
    response = client.get(
        "/api/v1/auth/me", headers={"Authorization": "Bearer not-a-real-token"}
    )

    assert response.status_code == 401


def test_me_returns_current_user(client, auth_headers):
    response = client.get("/api/v1/auth/me", headers=auth_headers)

    assert response.status_code == 200
    assert response.json()["email"].startswith("owner-")
