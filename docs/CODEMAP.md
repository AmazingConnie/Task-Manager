# Code Map

Paths are relative to the repository root. Files marked (not read) were only listed, not opened.

## 1. File tree
- `run.py`: dev entry; `app = create_app()` (:10), `app.run(host=127.0.0.1)` (:13)
- `app/__init__.py`: app factory `create_app` (:12), config, blueprint registration (:25-33), `create_all` (:36-37)
- `app/config.py`: `BASE_DIR`, `ATTACHMENTS_DIR` (:5, :7)
- `app/extensions.py`: shared `db = SQLAlchemy()` (:5)
- `app/models.py`: `TaskStatus` (:8), `PRIORITIES` (:21), `Task` model (:24)
- `app/errors.py`: `AppError`, `ValidationError`, `NotFoundError`, JSON error handler (:6-33)
- `app/routes/tasks.py`: task HTTP handlers (`/tasks`)
- `app/routes/stats.py`: `GET /stats`
- `app/routes/admin.py`: `POST /admin/reset` plus bearer-token helper
- `app/routes/attachments.py`: `GET /attachments/<path>` file download
- `app/routes/__init__.py`: empty
- `app/services/tasks.py`: task business logic and all task DB access
- `app/services/stats.py`: dashboard summary query
- `app/services/__init__.py`: empty
- `tests/conftest.py`: `app` and `client` fixtures
- `tests/test_smoke.py`, `test_tasks_service.py`, `test_search.py`, `test_stats.py`, `test_bug17.py`, `test_security.py`, `test_guard.py`: see section 8
- `tests/__init__.py`: empty
- Top level: `pyproject.toml` (pytest/coverage/ruff config), `requirements.txt`, `.env.example` (SECRET_KEY, ADMIN_TOKEN, MAILER_*), `attachments/welcome.txt`, `.claude/settings.json` (deny rules, PreToolUse hook), `.claude/hooks/guard.py` (blocks secret reads, curl, rm -rf, force push), `.claude/commands/security-scan.md` (not read), `CLAUDE.md`, `README.md`, `.gitignore`, `docs/feature-spec.md`, `docs/brief-template.md` (not read)

## 2. Entry points
- Blueprints are created in each route module (`tasks.py:7`, `stats.py:7`, `admin.py:10`, `attachments.py:5`).
- They are registered in `create_app` at `app/__init__.py:30-33`. Error handler at `:34`.
- Config: `create_app` reads env directly (`:15-18`): `DATABASE_URL` (default `sqlite:///tasks.db`), `SECRET_KEY`, `ADMIN_TOKEN`. `config` dict overrides after (`:20-21`).
- `FLASK_DEBUG=1` enables debug in `run.py:13`.

## 3. Routes
| Method, path | Handler (file:line) | Service |
|---|---|---|
| GET /tasks | `routes/tasks.py:11` list_tasks | `list_tasks` (tasks.py:78) |
| POST /tasks | `:19` create_task | `create_task` (:56) |
| GET /tasks/tagged | `:32` tasks_with_tag | `tasks_with_tag` (:148) |
| GET /tasks/search | `:38` search_tasks | `search_tasks` (:126) |
| GET /tasks/<id> | `:44` get_task | `get_task` (:70) |
| PATCH /tasks/<id> | `:49` update_task | `update_task` (:88) |
| POST /tasks/<id>/complete | `:55` complete_task | `complete_task` (:111) |
| DELETE /tasks/<id> | `:60` delete_task | `delete_task` (:119) |
| GET /stats | `routes/stats.py:11` stats | `task_summary` (stats.py:15) |
| POST /admin/reset | `routes/admin.py:20` reset | none; direct `Task.query.delete()` (:28) |
| GET /attachments/<path:filename> | `routes/attachments.py:9` download | none; `send_from_directory` (:11) |

## 4. Services
`services/tasks.py` (all raise `ValidationError`/`NotFoundError`; no bare exceptions):
- `create_task` (:56) inserts Task. Raises ValidationError via `_validate_title` (:17, :20), `_validate_priority` (:26), `_parse_due_date` (:45).
- `get_task` (:70) reads Task. Raises NotFoundError (:74).
- `list_tasks` (:78) filters by status/priority, oldest first. Raises ValidationError from `_validate_status` (:33).
- `update_task` (:88) edits allowed fields. Raises ValidationError (:92), plus NotFoundError via get_task.
- `complete_task` (:111) sets status to COMPLETED. NotFoundError via get_task.
- `delete_task` (:119) deletes Task. NotFoundError via get_task.
- `search_tasks` (:126) ilike on title/description, escaped. Raises ValidationError (:132).
- `tasks_with_tag` (:148) raw SQL on `task` table (:154-157). Raises ValidationError (:152).

`services/stats.py`:
- `task_summary` (:15) counts Task rows by status, overdue, completion rate. Models: Task, TaskStatus. No errors raised.

## 5. Models (`app/models.py`)
- Single table `task` (Flask-SQLAlchemy default name), no relationships.
- Columns (:27-34): id Integer PK; title String(120) not null; description Text not null default ""; status String(20) default "todo"; priority String(10) default "medium"; due_date Date null; tags String(200) default "" (comma-joined); created_at DateTime UTC.
- `TaskStatus` (:8-18): TODO="todo", IN_PROGRESS="in_progress", COMPLETED="completed"; ALL; LEGACY_ALIASES {"done": COMPLETED}.
- `PRIORITIES` (:21): ("low", "medium", "high").
- `Task.to_dict` (:36-47).

## 6. Errors
- `AppError` (status 500) base; `ValidationError` (400); `NotFoundError` (404) at `errors.py:6-25`.
- `register_error_handlers` (:28) returns `{"error": message}` with the status code.

## 7. Config settings
- `app/config.py`: only `ATTACHMENTS_DIR` is used (`__init__.py:19`, `attachments.py:11`).
- `SECRET_KEY` is set (`__init__.py:17`) but never read. `MAILER_*` in `.env.example` is not read by app code.
- `TESTING`, `SQLALCHEMY_*`, `ADMIN_TOKEN` also come from env or test config.

## 8. Tests
- `conftest.py:9-21`: `app` fixture (in-memory SQLite, app context, drop_all on teardown); `client` fixture = `app.test_client()`.
- `test_smoke.py`: list empty, create 201, missing title 400.
- `test_tasks_service.py`: service unit tests for create/get/list/update/complete/delete.
- `test_search.py`: search service and `/tasks/search` route.
- `test_stats.py`: `task_summary` and `/stats`.
- `test_bug17.py`: complete flow via routes.
- `test_security.py`: tag SQL injection, attachment traversal, admin token auth, env secrets (own `admin_client` fixture).
- `test_guard.py`: runs `.claude/hooks/guard.py` as a subprocess. Not app code.
- No apparent coverage: routes GET/PATCH/DELETE `/tasks/<id>` (service-only tests), `/tasks` filter query params at route level, `_clean_tags` directly (only indirectly).

## 9. Notable observations
- Convention deviation: `admin.py:28-29` does DB access in a route. Services own DB access per CLAUDE.md.
- Convention deviation: `admin.py:24,27` builds error JSON by hand, bypassing `AppError` (`errors.py:1` says routes never do).
- Route handlers in `tasks.py`, `stats.py`, `attachments.py` have no docstrings.
- Status literals: none in service or route code. "done" appears only as the legacy alias (`models.py:18`). Priority default "medium" is a literal (`routes/tasks.py:24`, `models.py:31`).
- Bare exceptions: none in `app/`.
- `routes/tasks.py:20-26,51`: body is not type-checked. A JSON list body would raise an unhandled TypeError or AttributeError, so 500 rather than 400.
- Admin risk: `ADMIN_TOKEN` unset fails closed with 403 (`admin.py:26`). Token must be in header. `compare_digest` is used. No rate limit, no confirmation, and reset deletes all tasks.
- Attachments: no auth, so anything in `attachments/` is public. Traversal is blocked by `send_from_directory`, covered by `test_security.py`.
- `create_app` runs `db.create_all()` on every call, including the import in `run.py:10`. Default DB is `tasks.db` relative to cwd.
