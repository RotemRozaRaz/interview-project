import logging

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from backend.app.api.deps import get_db, get_current_user
from backend.app.models.note import Note
from backend.app.models.tag import Tag, NoteTag
from backend.app.models.user import User
from backend.app.schemas.tag import TagOut, NoteTagsUpdate, NoteTagsOut

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/notes/{note_id}/tags", tags=["note-tags"])

# Authorization enforced by NoteAuthorizationMiddleware:
#   GET  → read  (owner, edit share, or read share)
#   PUT  → edit  (owner or edit share)


@router.get("", response_model=NoteTagsOut)
def get_note_tags(
    note_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    note = db.get(Note, note_id)
    tags = [TagOut.model_validate(t) for t in note.tags]
    logger.info("note tags retrieved", extra={"note_id": note_id, "count": len(tags)})
    return NoteTagsOut(tags=tags)


@router.put("", response_model=NoteTagsOut)
def update_note_tags(
    note_id: int,
    payload: NoteTagsUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    note = db.get(Note, note_id)

    # Deduplicate tag IDs
    unique_tag_ids = list(set(payload.tag_ids))

    # Verify all tags exist and belong to the note owner
    if unique_tag_ids:
        tags = db.scalars(
            select(Tag).where(Tag.id.in_(unique_tag_ids), Tag.owner_id == note.owner_id)
        ).all()

        found_ids = {t.id for t in tags}
        missing = set(unique_tag_ids) - found_ids
        if missing:
            logger.warning("note tags update: invalid tag IDs", extra={"note_id": note_id, "missing_ids": sorted(missing)})
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Tags not found or not owned by the note owner: {sorted(missing)}",
            )
    else:
        tags = []

    # Replace all tags (clear existing, set new)
    note.tags = list(tags)
    db.commit()
    db.refresh(note)

    logger.info("note tags updated", extra={"note_id": note_id, "tag_ids": unique_tag_ids})
    return NoteTagsOut(tags=[TagOut.model_validate(t) for t in note.tags])
