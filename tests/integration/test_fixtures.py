"""Verify reusable sample data and authentication connectivity."""


def test_sample_products(client, sample_data):
    """Verify that seeded products are accessible through the API."""

    response = client.get("/products")

    assert response.status_code == 200
    assert len(response.json()) == 2

    product_ids = {
        product["id"]
        for product in response.json()
    }

    assert product_ids == set(sample_data["products"].values())


def test_sample_customer_login(client, sample_data):
    """Verify that a seeded customer can authenticate successfully."""

    response = client.post(
        "/auth/login",
        json={
            "email": "customer1@example.com",
            "password": sample_data["password"],
        },
    )

    assert response.status_code == 200
    assert "access_token" in response.json()
    assert response.json()["token_type"] == "bearer"