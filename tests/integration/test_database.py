"""Verify test database isolation and application connectivity."""

from sqlalchemy import text


def test_database_identity(test_engine):
    """Ensure the runtime connection uses the isolated test database."""

    with test_engine.connect() as connection:
        result = connection.execute(
            text("SELECT current_database(), current_user")
        ).one()

    assert result[0] == "transorix_test_db"
    assert result[1] == "transorix_test_app"


def test_application_connectivity(client):
    """Verify product retrieval through the isolated application."""

    response = client.get("/products")

    assert response.status_code == 200
    assert response.json() == []