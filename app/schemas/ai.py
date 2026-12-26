
from typing import Literal

from pydantic import BaseModel, Field


class AIChatMessage(BaseModel):
    role: Literal["user", "assistant"]

    content: str = Field(
        min_length=1,
        max_length=2000
    )

    selection_options: list[dict] | None = None


class AIChatRequest(BaseModel):
    message: str = Field(
        min_length=1,
        max_length=1000,
        description="User's food-related message"
    )

    history: list[AIChatMessage] = Field(
        default_factory=list,
        max_length=20,
        description="Previous conversation messages"
    )


class AIChatResponse(BaseModel):
    reply: str
    selection_options: list[dict] | None = None
