from types import SimpleNamespace

import pytest
from fastapi.testclient import TestClient

from app.main import app
from app.api.auth import get_current_user


@pytest.fixture
def client():
    app.dependency_overrides[get_current_user] = lambda: SimpleNamespace(
        id=999999,
        diet="veg",
        allergens=[]
    )

    yield TestClient(app)

    app.dependency_overrides.clear()


def test_direct_order_placement_is_disabled(client):
    response = client.post("/api/orders/")
    assert response.status_code == 400
    assert "Direct order placement is disabled" in response.json()["detail"]


def test_preview_rejects_missing_delivery_address(client):
    response = client.post("/api/orders/preview", json={})
    assert response.status_code == 400


def test_confirm_rejects_missing_confirmation_id(client):
    response = client.post(
        "/api/orders/confirm",
        json={"user_confirmed": True}
    )
    assert response.status_code == 400
