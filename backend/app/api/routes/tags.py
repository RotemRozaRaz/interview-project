import logging

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from backend.app.api.deps import get_db, get_current_user
from backend.app.models.tag import Tag
from backend.app.models.user import User
from backend.app.schemas.tag import TagCreate, TagOut

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/tags", tags=["tags"])


@router.post("", response_model=TagOut, status_code=status.HTTP_201_CREATED)
def create_tag(
    payload: TagCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    tag = Tag(owner_id=current_user.id, name=payload.name)
    db.add(tag)

    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        logger.warning("tag creation failed: duplicate name", extra={"tag_name": payload.name})
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Tag with this name already exists",
        )

    db.refresh(tag)
    logger.info("tag created", extra={"tag_id": tag.id, "tag_name": tag.name})
    return tag


@router.get("", response_model=list[TagOut])
def list_tags(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    tags = db.scalars(
        select(Tag)
        .where(Tag.owner_id == current_user.id)
        .order_by(Tag.name)
    ).all()
    logger.info("tags listed", extra={"count": len(tags)})
    return tags
