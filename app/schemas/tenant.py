
from uuid import UUID

from pydantic import BaseModel, Field, ConfigDict


class TenantCreate(BaseModel):
    name: str = Field(
        min_length=2,
        max_length=255
    )


class TenantResponse(BaseModel):
    id: UUID
    name: str
    api_key: str
