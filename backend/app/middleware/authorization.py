import logging
import re

from fastapi import status
from fastapi.responses import JSONResponse
from sqlalchemy import select
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.requests import Request

from backend.app.core.security import decode_token
from backend.app.db.session import SessionLocal
from backend.app.models.note import Note
from backend.app.models.note_share import NoteShare

logger = logging.getLogger(__name__)

# Matches /notes/{note_id} and /notes/{note_id}/...
_NOTE_PATH_RE = re.compile(r"^/notes/(\d+)(?:/|$)")

# Role hierarchy: owner > edit > read
_ROLE_RANK = {"read": 0, "edit": 1, "owner": 2}


def _required_role(method: str, is_shares_path: bool) -> str:
    """Determine the minimum role required for a given method + path."""
    if is_shares_path:
        return "owner"
    if method == "GET":
        return "read"
    if method == "PUT":
        return "edit"
    # DELETE and anything else on /notes/{id}
    return "owner"


def _resolve_role(note: Note, user_id: int, db) -> str | None:
    """Determine the user's role for a note: 'owner', 'edit', 'read', or None."""
    if note.owner_id == user_id:
        return "owner"

    share = db.scalar(
        select(NoteShare).where(
            NoteShare.note_id == note.id,
            NoteShare.shared_with_id == user_id,
        )
    )
    if share:
        return share.permission.value  # "read" or "edit"

    return None


class NoteAuthorizationMiddleware(BaseHTTPMiddleware):
    async def dispatch(self, request: Request, call_next):
        match = _NOTE_PATH_RE.match(request.url.path)
        if not match:
            return await call_next(request)

        note_id = int(match.group(1))
        is_shares_path = "/shares" in request.url.path

        # Extract user_id from JWT; if missing/invalid, pass through
        # and let get_current_user dependency return 401.
        auth_header = request.headers.get("authorization", "")
        if not auth_header.lower().startswith("bearer "):
            return await call_next(request)

        token = auth_header.split(" ", 1)[1]
        try:
            payload = decode_token(token)
            user_id = int(payload["sub"])
        except Exception:
            return await call_next(request)

        db = SessionLocal()
        try:
            note = db.get(Note, note_id)
            if not note:
                return JSONResponse(
                    status_code=status.HTTP_404_NOT_FOUND,
                    content={"detail": "Note not found"},
                )

            actual_role = _resolve_role(note, user_id, db)
            required = _required_role(request.method, is_shares_path)

            if actual_role is None:
                # Return 404 to avoid leaking note existence
                logger.warning("authorization: no access", extra={"note_id": note_id, "method": request.method})
                return JSONResponse(
                    status_code=status.HTTP_404_NOT_FOUND,
                    content={"detail": "Note not found"},
                )

            if _ROLE_RANK[actual_role] < _ROLE_RANK[required]:
                logger.warning("authorization: insufficient permission", extra={"note_id": note_id, "actual_role": actual_role, "required_role": required})
                return JSONResponse(
                    status_code=status.HTTP_403_FORBIDDEN,
                    content={"detail": "Not authorized to access this note"},
                )

            # Make the note available to route handlers via request.state
            request.state.note = note
            request.state.note_role = actual_role
            logger.info("authorization: granted", extra={"note_id": note_id, "role": actual_role, "method": request.method})
        finally:
            db.close()

        return await call_next(request)
