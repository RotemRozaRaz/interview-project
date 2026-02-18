import logging

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from backend.app.api.deps import get_db, get_current_user
from backend.app.models.note_share import NoteShare
from backend.app.models.user import User
from backend.app.schemas.share import ShareCreate, ShareUpdate, ShareOut

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/notes/{note_id}/shares", tags=["shares"])

# Authorization (owner-only) is enforced by NoteAuthorizationMiddleware


@router.post("", response_model=ShareOut, status_code=status.HTTP_201_CREATED)
def create_share(
    note_id: int,
    payload: ShareCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    if payload.shared_with_id == current_user.id:
        logger.warning("share rejected: self-share", extra={"note_id": note_id})
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Cannot share a note with yourself")

    target_user = db.get(User, payload.shared_with_id)
    if not target_user:
        logger.warning("share rejected: target not found", extra={"note_id": note_id, "target_user_id": payload.shared_with_id})
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Target user not found")

    share = NoteShare(
        note_id=note_id,
        shared_with_id=payload.shared_with_id,
        permission=payload.permission,
    )
    db.add(share)

    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        logger.warning("share rejected: duplicate", extra={"note_id": note_id, "target_user_id": payload.shared_with_id})
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Note is already shared with this user")

    db.refresh(share)

    logger.info("note shared", extra={"note_id": note_id, "share_id": share.id, "target_user_id": share.shared_with_id, "permission": share.permission.value})
    return ShareOut(
        id=share.id,
        note_id=share.note_id,
        shared_with_id=share.shared_with_id,
        permission=share.permission,
        shared_with_email=target_user.email,
        shared_with_display_name=target_user.display_name,
        created_at=share.created_at,
    )


@router.get("", response_model=list[ShareOut])
def list_shares(
    note_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    stmt = (
        select(NoteShare, User)
        .join(User, NoteShare.shared_with_id == User.id)
        .where(NoteShare.note_id == note_id)
        .order_by(NoteShare.created_at.desc())
    )
    rows = db.execute(stmt).all()

    logger.info("shares listed", extra={"note_id": note_id, "count": len(rows)})
    return [
        ShareOut(
            id=share.id,
            note_id=share.note_id,
            shared_with_id=share.shared_with_id,
            permission=share.permission,
            shared_with_email=user.email,
            shared_with_display_name=user.display_name,
            created_at=share.created_at,
        )
        for share, user in rows
    ]


@router.patch("/{share_id}", response_model=ShareOut)
def update_share(
    note_id: int,
    share_id: int,
    payload: ShareUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    share = db.scalar(
        select(NoteShare).where(NoteShare.id == share_id, NoteShare.note_id == note_id)
    )
    if not share:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Share not found")

    share.permission = payload.permission
    db.commit()
    db.refresh(share)

    target_user = db.get(User, share.shared_with_id)

    logger.info("share updated", extra={"note_id": note_id, "share_id": share_id, "permission": share.permission.value})
    return ShareOut(
        id=share.id,
        note_id=share.note_id,
        shared_with_id=share.shared_with_id,
        permission=share.permission,
        shared_with_email=target_user.email if target_user else None,
        shared_with_display_name=target_user.display_name if target_user else None,
        created_at=share.created_at,
    )


@router.delete("/{share_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_share(
    note_id: int,
    share_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    share = db.scalar(
        select(NoteShare).where(NoteShare.id == share_id, NoteShare.note_id == note_id)
    )
    if not share:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Share not found")

    db.delete(share)
    db.commit()
    logger.info("share deleted", extra={"note_id": note_id, "share_id": share_id})
