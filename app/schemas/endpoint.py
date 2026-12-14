from pydantic import BaseModel, Field, HttpUrl
from uuid import UUID


class EndpointCreate(BaseModel):
    url: HttpUrl
    subscribed_events: list[str] = Field(min_length=1)


class EndpointResponse(BaseModel):
    id: UUID
    url: str
    subscribed_events: list[str]
    is_active: bool
class EndpointUpdate(BaseModel):
    url: HttpUrl | None = None
    subscribed_events: list[str] | None = Field(
        default=None,
        min_length=1
    )
    is_active: bool | None = None