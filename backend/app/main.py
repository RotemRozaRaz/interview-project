from backend.app.core.config import get_settings
from backend.app.core.logging import setup_logging

settings = get_settings()
setup_logging(level=settings.LOG_LEVEL)

from fastapi import FastAPI
from backend.app.api.routes.auth import router as auth_router
from backend.app.api.routes.users import router as users_router
from backend.app.api.routes.notes import router as notes_router
from backend.app.api.routes.shares import router as shares_router
from backend.app.api.routes.tags import router as tags_router
from backend.app.api.routes.note_tags import router as note_tags_router
from backend.app.middleware.authorization import NoteAuthorizationMiddleware
from backend.app.middleware.request_context import RequestContextMiddleware
from backend.app.db import base  # noqa: F401


app = FastAPI()

app.add_middleware(NoteAuthorizationMiddleware)
app.add_middleware(RequestContextMiddleware)

app.include_router(auth_router)
app.include_router(users_router)
app.include_router(notes_router)
app.include_router(shares_router)
app.include_router(tags_router)
app.include_router(note_tags_router)

@app.get("/")
def root():
    return {"status": "ok"}

@app.get("/health")
def health():
    return {"status": "ok"}

@app.get("/ping")
def ping():
    return {"ping": "pong"}
