import logging

from fastapi import APIRouter, Depends, Query, status
from sqlalchemy import or_, select
from sqlalchemy.orm import Session

from backend.app.api.deps import get_db, get_current_user
from backend.app.models.note import Note
from backend.app.models.tag import Tag
from backend.app.models.user import User
from backend.app.schemas.note import NoteCreate, NoteUpdate, NoteOut

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/notes", tags=["notes"])


@router.post("", response_model=NoteOut, status_code=status.HTTP_201_CREATED)
def create_note(
    payload: NoteCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    note = Note(
        owner_id=current_user.id,
        title=payload.title,
        content=payload.content,
        pinned=payload.pinned,
    )
    db.add(note)
    db.commit()
    db.refresh(note)
    logger.info("note created", extra={"note_id": note.id})
    return note


@router.get("", response_model=list[NoteOut])
def list_notes(
    q: str | None = None,
    tag_ids: list[int] = Query(default=[]),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    from backend.app.models.note_share import NoteShare

    stmt = select(Note).where(
        or_(
            Note.owner_id == current_user.id,
            Note.id.in_(
                select(NoteShare.note_id).where(NoteShare.shared_with_id == current_user.id)
            ),
        )
    )

    if q:
        pattern = f"%{q}%"
        stmt = stmt.where(
            or_(Note.title.ilike(pattern), Note.content.ilike(pattern))
        )

    for tag_id in tag_ids:
        stmt = stmt.where(Note.tags.any(Tag.id == tag_id))

    notes = db.scalars(stmt.order_by(Note.created_at.desc())).all()
    logger.info("notes listed", extra={"count": len(notes), "has_query": q is not None, "tag_filter_count": len(tag_ids)})
    return notes


@router.get("/{note_id}", response_model=NoteOut)
def get_note(
    note_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    # Note is fetched and authorized by NoteAuthorizationMiddleware
    note = db.get(Note, note_id)
    logger.info("note retrieved", extra={"note_id": note_id})
    return note


@router.put("/{note_id}", response_model=NoteOut)
def update_note(
    note_id: int,
    payload: NoteUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    # Authorization (owner or edit share) enforced by middleware
    note = db.get(Note, note_id)

    update_data = payload.model_dump(exclude_unset=True)
    for field, value in update_data.items():
        setattr(note, field, value)

    db.commit()
    db.refresh(note)
    logger.info("note updated", extra={"note_id": note_id, "fields_updated": list(update_data.keys())})
    return note


@router.delete("/{note_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_note(
    note_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    # Authorization (owner only) enforced by middleware
    note = db.get(Note, note_id)

    db.delete(note)
    db.commit()
    logger.info("note deleted", extra={"note_id": note_id})
