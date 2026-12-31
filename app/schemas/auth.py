
import re
from typing import Literal

from pydantic import BaseModel, Field, field_validator


Diet = Literal["veg", "jain", "eggetarian", "nonveg"]


class UserRegister(BaseModel):
    full_name: str = Field(min_length=2, max_length=120)
    email: str = Field(min_length=5, max_length=255)
    password: str = Field(min_length=8, max_length=128)
    city: str = Field(min_length=1, max_length=120)
    diet: Diet = "nonveg"
    allergens: list[str] = Field(default_factory=list)
    default_budget: float = Field(default=500, gt=0)

    @field_validator("full_name")
    @classmethod
    def clean_full_name(cls, value):
        value = " ".join(value.split())
        if len(value) < 2:
            raise ValueError("Full name must contain at least 2 characters")
        return value
    @field_validator("email")
    @classmethod
    def validate_email(cls, value):
        value = value.strip().lower()

        if not re.fullmatch(r"[^@\s]+@[^@\s]+\.[^@\s]+", value):
            raise ValueError("Enter a valid email address")

        return value

    @field_validator("city")
    @classmethod
    def clean_city(cls, value):
        value = value.strip()

        allowed_cities = {
            "Bengaluru",
            "Chennai",
            "Delhi",
            "Hyderabad",
            "Mumbai",
            "Pune",
        }

        if value not in allowed_cities:
            raise ValueError(
                "Please select a supported city: Bengaluru, Chennai, Delhi, Hyderabad, Mumbai, or Pune"
            )

        return value



    @field_validator("allergens")
    @classmethod
    def clean_allergens(cls, values):
        return list({
            item.strip().lower()
            for item in values
            if item.strip()
        })


class UserLogin(BaseModel):
    email: str
    password: str


    @field_validator("email")
    @classmethod
    def clean_email(cls, value):
        return value.strip().lower()


class FirebaseLogin(BaseModel):
    id_token: str = Field(min_length=1)



class GoogleLogin(BaseModel):
    id_token: str = Field(min_length=1)


class UserProfileUpdate(BaseModel):
    city: str | None = Field(default=None, min_length=1, max_length=120)
    address: str | None = Field(default=None, min_length=1, max_length=500)
    diet: Diet | None = None
    allergens: list[str] | None = None
    default_budget: float | None = Field(default=None, gt=0)

    @field_validator("city")
    @classmethod
    def clean_city(cls, value):
        return value.strip() if value is not None else value

    @field_validator("address")
    @classmethod
    def clean_address(cls, value):
        return value.strip() if value is not None else value

    @field_validator("allergens")
    @classmethod
    def clean_allergens(cls, values):
        if values is None:
            return values

        return list({
            item.strip().lower()
            for item in values
            if item.strip()
        })


class UserResponse(BaseModel):
    full_name: str | None = None
    id: int
    email: str | None
    phone_number: str | None = None
    city: str
    address: str
    diet: str
    allergens: list[str]
    default_budget: float

    model_config = {"from_attributes": True}


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"


class AuthResponse(BaseModel):
    message: str
    user: UserResponse
    access_token: str
    token_type: str = "bearer"




