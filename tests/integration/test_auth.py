"""Verify authentication, authorization, and account security."""


def test_authenticated_user(client, sample_data, auth_headers):
    """Verify that an authenticated customer can retrieve their identity."""

    response = client.get(
        "/auth/me",
        headers=auth_headers("customer1@example.com"),
    )

    assert response.status_code == 200
    assert response.json()["email"] == "customer1@example.com"
    assert response.json()["role"] == "customer"
    assert "password_hash" not in response.json()


def test_missing_token(client):
    """Reject protected requests without authentication credentials."""

    response = client.get("/auth/me")

    assert response.status_code == 401


def test_invalid_token(client):
    """Reject requests containing an invalid JWT."""

    response = client.get(
        "/auth/me",
        headers={"Authorization": "Bearer invalid-token"},
    )

    assert response.status_code == 401


def test_invalid_password(client, sample_data):
    """Reject authentication attempts using incorrect passwords."""

    response = client.post(
        "/auth/login",
        json={
            "email": "customer1@example.com",
            "password": "incorrect-password",
        },
    )

    assert response.status_code == 401


def test_customer_inventory_access(client, auth_headers):
    """Prevent customers from accessing administrator-only inventory APIs."""

    response = client.get(
        "/inventory",
        headers=auth_headers("customer1@example.com"),
    )

    assert response.status_code == 403


def test_admin_inventory_access(client, auth_headers):
    """Permit administrators to retrieve inventory records."""

    response = client.get(
        "/inventory",
        headers=auth_headers("admin@example.com"),
    )

    assert response.status_code == 200
    assert len(response.json()) == 2


def test_role_escalation(client, sample_data):
    """Prevent public registration from assigning administrative roles."""

    response = client.post(
        "/auth/register",
        json={
            "email": "unregistered@example.com",
            "password": sample_data["password"],
            "role": "admin",
        },
    )

    assert response.status_code == 422


def test_password_not_exposed(client):
    """Ensure validation errors do not expose submitted passwords."""

    response = client.post(
        "/auth/register",
        json={
            "email": "newuser@example.com",
            "password": "secret123",
        },
    )

    assert response.status_code == 422
    assert "secret123" not in response.text


def test_customer_registration(client, sample_data):
    """Verify successful registration with the default customer role."""

    response = client.post(
        "/auth/register",
        json={
            "email": "newcustomer@example.com",
            "password": sample_data["password"],
        },
    )

    assert response.status_code == 201
    assert response.json()["email"] == "newcustomer@example.com"
    assert response.json()["role"] == "customer"
    assert "password_hash" not in response.json()


def test_duplicate_registration(client, sample_data):
    """Prevent multiple registrations using the same email address."""

    response = client.post(
        "/auth/register",
        json={
            "email": "customer1@example.com",
            "password": sample_data["password"],
        },
    )

    assert response.status_code == 409


def test_inactive_user(
    client, sample_data, migration_engine, auth_headers
):
    """Reject inactive accounts, including previously issued access tokens."""

    from sqlalchemy import text

    email = "customer1@example.com"
    headers = auth_headers(email)

    # Deactivate the customer directly within the test database.
    with migration_engine.begin() as connection:
        connection.execute(
            text("""
                UPDATE public.users
                SET is_active = false
                WHERE email = :email
            """),
            {"email": email},
        )

    # Reject new authentication attempts.
    login_response = client.post(
        "/auth/login",
        json={
            "email": email,
            "password": sample_data["password"],
        },
    )

    assert login_response.status_code == 401

    # Reject protected requests using previously issued tokens.
    protected_response = client.get(
        "/auth/me",
        headers=headers,
    )

    assert protected_response.status_code == 401


def test_expired_token(client, auth_headers):
    """Reject a correctly signed JWT whose expiration time has passed."""

    import os
    from time import time

    import jwt

    # Extract the claims from a valid test token.
    headers = auth_headers("customer1@example.com")
    token = headers["Authorization"].split(" ", 1)[1]

    claims = jwt.decode(
        token,
        options={"verify_signature": False},
    )

    # Simulate a token issued and expired in the past.
    claims["iat"] = int(time()) - 7200
    claims["exp"] = int(time()) - 3600

    expired_token = jwt.encode(
        claims,
        os.environ["JWT_SECRET_KEY"],
        algorithm="HS256",
    )

    response = client.get(
        "/auth/me",
        headers={"Authorization": f"Bearer {expired_token}"},
    )

    assert response.status_code == 401
