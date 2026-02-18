from pydantic import BaseModel, ConfigDict, Field
from datetime import datetime


class NoteCreate(BaseModel):
    title: str = Field(min_length=1, max_length=200)
    content: str = Field(min_length=1)
    pinned: bool = False


class NoteUpdate(BaseModel):
    title: str | None = Field(default=None, min_length=1, max_length=200)
    content: str | None = Field(default=None, min_length=1)
    pinned: bool | None = None


class NoteOut(BaseModel):
    id: int
    owner_id: int
    title: str
    content: str
    pinned: bool
    created_at: datetime | None = None
    updated_at: datetime | None = None

    model_config = ConfigDict(from_attributes=True)
