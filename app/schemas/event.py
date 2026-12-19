from typing import Any
from pydantic import BaseModel, Field


class EventCreate(BaseModel):
    event_type: str = Field(min_length=1, max_length=100)
    payload: dict[str, Any]


class EventResponse(BaseModel):
    event_id: str
    status: str
    deliveries_created: int