"""What the request bodies of every endpoint have in common."""

from pydantic import BaseModel, ConfigDict

MODEL_NAME = r"^\S{1,200}$"


class Body(BaseModel):
    model_config = ConfigDict(extra="forbid")
