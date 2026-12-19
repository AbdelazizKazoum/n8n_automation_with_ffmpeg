"""Public production input shared by the queue and planner."""
from typing import Literal
from pydantic import BaseModel, Field
from appearance import Look


class Topic(BaseModel):
    visuals: Look | None = None
    topic: str = Field(min_length=3, max_length=160)
    level: Literal["A1", "A2", "B1", "B2"] = "A1"
    pace: Literal["natural", "slow", "extra_slow"] = "natural"
    format: Literal["podcast", "lesson"] = "podcast"
    provider: Literal["local", "gemini"] = "local"
    minutes: int = Field(default=2, ge=1, le=20)

