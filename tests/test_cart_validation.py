from types import SimpleNamespace

import pytest
from fastapi import HTTPException

from app.api.cart import validate_dish_for_user


def make_dish(veg_type="veg", jain_friendly=False, allergens=None):
    return SimpleNamespace(
        name="Test Dish",
        veg_type=veg_type,
        jain_friendly=jain_friendly,
        allergens=allergens or []
    )


def make_user(diet="veg", allergens=None):
    return SimpleNamespace(
        diet=diet,
        allergens=allergens or []
    )


def test_jain_user_rejects_nonvegetarian_dish():
    with pytest.raises(HTTPException):
        validate_dish_for_user(
            make_dish(veg_type="nonveg", jain_friendly=True),
            make_user("jain")
        )


def test_jain_user_rejects_non_jain_vegetarian_dish():
    with pytest.raises(HTTPException):
        validate_dish_for_user(
            make_dish(veg_type="veg", jain_friendly=False),
            make_user("jain")
        )


def test_eggetarian_user_accepts_egg_dish():
    validate_dish_for_user(
        make_dish(veg_type="egg"),
        make_user("eggetarian")
    )


def test_eggetarian_user_rejects_nonvegetarian_dish():
    with pytest.raises(HTTPException):
        validate_dish_for_user(
            make_dish(veg_type="nonveg"),
            make_user("eggetarian")
        )


def test_milk_and_dairy_allergen_aliases_match():
    with pytest.raises(HTTPException):
        validate_dish_for_user(
            make_dish(allergens=["dairy"]),
            make_user("veg", allergens=["milk"])
        )


def test_invalid_diet_is_rejected():
    with pytest.raises(HTTPException):
        validate_dish_for_user(
            make_dish(),
            make_user("invalid")
        )


def test_matching_allergens_are_rejected():
    with pytest.raises(HTTPException):
        validate_dish_for_user(
            make_dish(allergens=["peanut"]),
            make_user("veg", allergens=["peanut"])
        )


def test_safe_vegetarian_dish_is_accepted():
    validate_dish_for_user(
        make_dish(veg_type="veg", allergens=["wheat"]),
        make_user("veg", allergens=["peanut"])
    )
