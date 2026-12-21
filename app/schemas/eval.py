from typing import Literal
from pydantic import BaseModel, Field

Diet = Literal["veg", "jain", "eggetarian", "nonveg"]

class EvalTokenRequest(BaseModel):
    diet: Diet = "nonveg"
    allergens: list[str] = Field(default_factory=list)
    city: str = Field(min_length=1, max_length=120)
    budget: float = Field(default=500, gt=0)

class EvalTokenResponse(BaseModel):
    token: str
