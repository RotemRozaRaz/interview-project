from pydantic import BaseModel, ConfigDict, EmailStr
from datetime import datetime

class UserOut(BaseModel):
    id: int
    email: EmailStr
    display_name: str
    created_at: datetime | None = None
    updated_at: datetime | None = None

    model_config = ConfigDict(from_attributes=True)
