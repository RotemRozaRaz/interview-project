# AI Tool Usage

## Tools I Used

- **Claude Code** (Claude Opus 4.6) — Anthropic's CLI agent for software engineering tasks. Used throughout the project for architecture design, code generation, test writing, and debugging.

## What Helped Most

**1. Test infrastructure design**
Setting up pytest with an in-memory SQLite database that works with both FastAPI's dependency injection and the custom Starlette middleware was non-trivial. Claude Code designed the `conftest.py` with `StaticPool`, `PRAGMA foreign_keys=ON` for cascade behavior, and the critical `_auth_mw.SessionLocal = _TestSession` patch that makes the authorization middleware use the test database. This would have taken significant trial and error to get right manually, especially the middleware patching — it's not a pattern documented in FastAPI's testing guides.

**2. Authorization middleware with role hierarchy**
The `NoteAuthorizationMiddleware` — a single middleware that intercepts all `/notes/{id}` requests, resolves the user's role (owner/edit/read/none), and enforces permissions based on both the HTTP method and the URL path — was generated as a coherent unit. The role hierarchy (`_ROLE_RANK` dict), the regex-based path matching, and the 404-vs-403 distinction for security were all produced correctly in one pass.

## What I Had to Fix

**1. LogRecord key collision**
When adding logging to `tags.py`, Claude Code used `extra={"name": payload.name}` in a `logger.warning()` call. Python's `logging.LogRecord` already has a `name` attribute (the logger name), and passing `name` in `extra` raises `KeyError: "Attempt to overwrite 'name' in LogRecord"`. This crashed the duplicate-tag test. The fix was simple — rename to `tag_name` — but it's the kind of bug that only surfaces at runtime, not during code review.

**2. Outdated package import path**
Claude Code generated `from pythonjsonlogger import jsonlogger` which was correct for `python-json-logger` v2/v3 but broke with v4 (which pip installed by default). The v4 package moved the module to `pythonjsonlogger.json`. The import error was clear and the fix was straightforward, but it shows AI training data lagging behind recent package releases.

## What AI Struggled With

**Context window limits on large sessions.** As the conversation grew across multiple features (CRUD, sharing, authorization, tags, search, logging), the session eventually ran out of context and had to be resumed with a summary. This caused some re-reading of files and minor re-orientation. For a project of this size it was manageable, but on a larger codebase the context loss would be more disruptive — important implementation details from earlier in the session can be lost in summarization.
