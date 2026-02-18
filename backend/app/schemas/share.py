import enum
from datetime import datetime

from pydantic import BaseModel, ConfigDict


class PermissionLevel(str, enum.Enum):
    READ = "read"
    EDIT = "edit"


class ShareCreate(BaseModel):
    shared_with_id: int
    permission: PermissionLevel = PermissionLevel.READ


class ShareUpdate(BaseModel):
    permission: PermissionLevel


class ShareOut(BaseModel):
    id: int
    note_id: int
    shared_with_id: int
    permission: PermissionLevel
    shared_with_email: str | None = None
    shared_with_display_name: str | None = None
    created_at: datetime | None = None

    model_config = ConfigDict(from_attributes=True)
