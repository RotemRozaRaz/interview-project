from __future__ import annotations

from datetime import datetime
from typing import TYPE_CHECKING

from sqlalchemy import (
    DateTime,
    Enum as SAEnum,
    ForeignKey,
    UniqueConstraint,
    func,
    text,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from backend.app.db.base_class import Base
from backend.app.schemas.share import PermissionLevel

if TYPE_CHECKING:
    from backend.app.models.note import Note
    from backend.app.models.user import User


class NoteShare(Base):
    __tablename__ = "note_shares"
    __table_args__ = (
        UniqueConstraint("note_id", "shared_with_id", name="uq_note_shares_note_user"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)

    note_id: Mapped[int] = mapped_column(
        ForeignKey("notes.id", ondelete="CASCADE"),
        index=True,
        nullable=False,
    )
    shared_with_id: Mapped[int] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"),
        index=True,
        nullable=False,
    )

    permission: Mapped[PermissionLevel] = mapped_column(
        SAEnum(
            PermissionLevel,
            name="permission_level",
            create_constraint=True,
            values_callable=lambda enum: [e.value for e in enum],
        ),
        nullable=False,
        server_default=text("'read'"),
    )

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False,
    )

    note: Mapped["Note"] = relationship(back_populates="shares")
    shared_with: Mapped["User"] = relationship(back_populates="shared_notes")
