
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
from app.services.ai_service import ai_service

def test_ai_cannot_execute_place_order():
    import asyncio

    result = asyncio.run(
        ai_service.execute_tool(
            token="test-token",
            tool_name="place_order",
            arguments={
                "confirmation_id": "fake",
                "user_confirmed": True
            }
        )
    )

    assert result == {
        "error": "This tool is not permitted."
    }
def test_ai_rejects_invalid_tool_arguments():
    import asyncio

    result = asyncio.run(
        ai_service.execute_tool(
            token="test-token",
            tool_name="view_cart",
            arguments=None
        )
    )

    assert result == {
        "error": "Invalid tool arguments."
    }
from unittest.mock import AsyncMock, patch


def test_ai_rejects_unknown_tool():
    import asyncio

    result = asyncio.run(
        ai_service.execute_tool(
            token="test-token",
            tool_name="delete_everything",
            arguments={}
        )
    )

    assert result == {
        "error": "This tool is not permitted."
    }


def test_ai_executes_allowed_tool_through_mcp():
    import asyncio

    mock_call = AsyncMock(
        return_value={"items": [], "total": 0}
    )

    async def run_test():
        with patch(
            "app.services.ai_service.call_mcp_tool",
            mock_call
        ):
            result = await ai_service.execute_tool(
                token="test-token",
                tool_name="view_cart",
                arguments={}
            )

        assert result == {"items": [], "total": 0}

        mock_call.assert_awaited_once_with(
            token="test-token",
            tool_name="view_cart",
            arguments={}
        )

    asyncio.run(run_test())



def test_ai_rejects_empty_message():
    import asyncio
    import pytest

    with pytest.raises(ValueError, match="Message cannot be empty"):
        asyncio.run(
            ai_service.generate_agent_response(
                message="",
                history=[],
                token="test-token"
            )
        )


def test_ai_rejects_whitespace_only_message():
    import asyncio
    import pytest

    with pytest.raises(ValueError, match="Message cannot be empty"):
        asyncio.run(
            ai_service.generate_agent_response(
                message="   ",
                history=[],
                token="test-token"
            )
        )


def test_ai_rejects_missing_authentication_token():
    import asyncio
    import pytest

    with pytest.raises(ValueError, match="Authentication token is required"):
        asyncio.run(
            ai_service.generate_agent_response(
                message="Find me vegetarian food",
                history=[],
                token=""
            )
        )
