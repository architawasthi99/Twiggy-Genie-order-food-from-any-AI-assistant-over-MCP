
from fastapi.testclient import TestClient
from unittest.mock import MagicMock

from app.main import app
from app.api.auth import get_current_user
from app.database import get_db
from app.models.user import User


def test_ai_returns_message_when_no_dishes_match():

    # Create a temporary test user
    test_user = User(
        id=999,
        city="Delhi",
        diet="veg",
        allergens=["peanut", "milk"],
        default_budget=700
    )

    # Mock database session
    mock_db = MagicMock()

    # Simulate available restaurants in Delhi
    mock_db.scalars.return_value.all.return_value = ["Delhi"]

    # Simulate no available dish results
    mock_db.execute.return_value.all.return_value = []

    # Override dependencies
    app.dependency_overrides[get_current_user] = lambda: test_user
    app.dependency_overrides[get_db] = lambda: mock_db

    try:
        with TestClient(app) as client:

            response = client.post(
                "/api/ai/chat",
                json={
                    "message": "Recommend dishes avoiding my allergens"
                }
            )

        assert response.status_code == 200

        data = response.json()

        assert "couldn't find available dishes" in (
            data["reply"].lower()
        )

        assert "dietary preferences" in data["reply"].lower()

        print("\nPASS: Empty-menu API test passed.")
        print("Response:", data["reply"])

    finally:
        app.dependency_overrides.clear()
