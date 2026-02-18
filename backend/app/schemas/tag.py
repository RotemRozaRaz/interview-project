from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field


class TagCreate(BaseModel):
    name: str = Field(min_length=1, max_length=100)


class TagOut(BaseModel):
    id: int
    name: str
    created_at: datetime | None = None

    model_config = ConfigDict(from_attributes=True)


class NoteTagsUpdate(BaseModel):
    tag_ids: list[int]


class NoteTagsOut(BaseModel):
    tags: list[TagOut]
