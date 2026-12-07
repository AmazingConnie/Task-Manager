# Code Map

All paths are relative to the repository root. "(not read)" marks files that were listed but not opened.

## 1. File tree

Skipped: .git, __pycache__, .venv, *.pyc.

**Root**
- `run.py`: dev-server entry point; builds the app at import and runs it on 127.0.0.1.
- `requirements.txt`: flask, flask-sqlalchemy, pytest, pytest-cov, ruff (no python-dotenv).
- `pyproject.toml`: pytest testpaths, coverage source=app, ruff line-length 100 with rules E,F,I,B.
- `.env.example`: template listing SECRET_KEY, ADMIN_TOKEN, MAILER_API_KEY, MAILER_SENDER.
- `.gitignore`: ignores .venv, __pycache__, *.db, .env, .env.* (except .env.example), caches.
- `CLAUDE.md`: project instructions (commands, architecture, conventions, do-not-touch rules).
- `README.md`: setup steps and API table.

**app/**
- `app/__init__.py`: `create_app` factory; config, db init, blueprint registration, error handlers, create_all.
- `app/config.py`: BASE_DIR and ATTACHMENTS_DIR constants.
- `app/extensions.py`: shared `db = SQLAlchemy()`.
- `app/models.py`: `Task` model, `TaskStatus` constants, `PRIORITIES`.
- `app/errors.py`: AppError, ValidationError, NotFoundError, JSON error handler.
- `app/routes/__init__.py`: empty.
- `app/routes/tasks.py`: task CRUD, search, tagged routes (`/tasks`).
- `app/routes/stats.py`: `GET /stats`.
- `app/routes/admin.py`: `POST /admin/reset` (bearer token).
- `app/routes/attachments.py`: `GET /attachments/<path>` file download.
- `app/routes/reports.py`: `GET /reports/overdue`.
- `app/routes/export.py`: `GET /export/tasks.csv`.
- `app/services/__init__.py`: empty.
- `app/services/tasks.py`: task business logic, validation, and all task DB access.
- `app/services/stats.py`: `task_summary` counts and overdue count.
- `app/services/reports.py`: `overdue_report` and date parsing.
- `app/services/export.py`: `tasks_csv` and CSV formula guard.

**attachments/**
- `attachments/welcome.txt`: the only file served by the attachments route.

**tests/**
- `tests/__init__.py`: empty.
- `tests/conftest.py`: `app` and `client` fixtures (in-memory SQLite).
- `tests/test_smoke.py`: basic list/create/400 checks on `/tasks`.
- `tests/test_tasks_service.py`: unit tests for services/tasks.py.
- `tests/test_search.py`: search service and `/tasks/search`.
- `tests/test_stats.py`: `task_summary` and `/stats`.
- `tests/test_bug17.py`: regression for complete + stats + status filter.
- `tests/test_security.py`: tagged SQL-injection, attachment traversal, admin auth, env secrets.
- `tests/test_reports.py`: overdue service and `/reports/overdue`.
- `tests/test_export.py`: CSV service and `/export/tasks.csv`.
- `tests/test_guard.py`: tests for `.claude/hooks/guard.py` (not app code).

**.claude/**
- `.claude/settings.json`: Claude Code settings (not read).
- `.claude/hooks/guard.py`: PreToolUse guard blocking .env access, network tools, rm -rf, force push (first 30 lines read).
- `.claude/commands/security-scan.md`: slash command doc (not read).
- `.claude/agents/explorer.md`: subagent definition (not read).
- `.claude/agents/validator.md`: subagent definition (not read).

**docs/**
- `docs/feature-spec.md`: Reports spec (overdue report, CSV export). Partially read.
- `docs/SPEC.md`: untracked; Calendar spec for `GET /reports/calendar`. Partially read.
- `docs/CODEMAP.md`: this file.
- `docs/REVIEW.md`: review doc (not read).
- `docs/brief-template.md`: brief template (not read).
- `docs/briefs/part-a-overdue.md`: delegation brief (not read).
- `docs/briefs/part-b-export.md`: delegation brief (not read).

## 2. Entry points

- `run.py:10` calls `create_app()` at import time. `run.py:13` runs `app.run(debug=FLASK_DEBUG=="1", host="127.0.0.1")`.
- `app/__init__.py:12` `create_app(config=None)`.
  - `:15` `DATABASE_URL`, default `sqlite:///tasks.db`.
  - `:16` `SQLALCHEMY_TRACK_MODIFICATIONS=False`.
  - `:17` `SECRET_KEY` from env.
  - `:18` `ADMIN_TOKEN` from env.
  - `:19` `ATTACHMENTS_DIR` from config.py.
  - `:20-21` caller `config` dict applied last, so it overrides env values.
  - `:23` `db.init_app(app)`.
  - `:25-30` imports the six `bp` objects.
  - `:32-37` registers them in this order: tasks, stats, admin, attachments, reports, export.
  - `:38` `register_error_handlers(app)`.
  - `:40-41` `db.create_all()` inside app context, on every factory call.
- Blueprints are created at: routes/tasks.py:7 (`/tasks`), routes/stats.py:7 (`/stats`), routes/admin.py:10 (`/admin`), routes/attachments.py:5 (`/attachments`), routes/reports.py:7 (`/reports`), routes/export.py:7 (`/export`).
- Error handler: `app/errors.py:31-33`, registered for `AppError` only (includes subclasses).
- Env vars read by app code: DATABASE_URL (`app/__init__.py:15`), SECRET_KEY (`:17`), ADMIN_TOKEN (`:18`), FLASK_DEBUG (`run.py:13`). No load_dotenv call exists in app/ or run.py.

## 3. Routes

| Method + path | Handler (file:line) | Service called (file:line) |
|---|---|---|
| GET /tasks | routes/tasks.py:11 `list_tasks` | services/tasks.py:78 `list_tasks` |
| POST /tasks | routes/tasks.py:19 `create_task` | services/tasks.py:56 `create_task` |
| GET /tasks/tagged | routes/tasks.py:32 `tasks_with_tag` | services/tasks.py:148 `tasks_with_tag` |
| GET /tasks/search | routes/tasks.py:38 `search_tasks` | services/tasks.py:126 `search_tasks` |
| GET /tasks/<int:task_id> | routes/tasks.py:44 `get_task` | services/tasks.py:70 `get_task` |
| PATCH /tasks/<int:task_id> | routes/tasks.py:49 `update_task` | services/tasks.py:88 `update_task` |
| POST /tasks/<int:task_id>/complete | routes/tasks.py:55 `complete_task` | services/tasks.py:111 `complete_task` |
| DELETE /tasks/<int:task_id> | routes/tasks.py:60 `delete_task` | services/tasks.py:119 `delete_task` |
| GET /stats | routes/stats.py:11 `stats` | services/stats.py:15 `task_summary` |
| POST /admin/reset | routes/admin.py:20 `reset` | none. DB access directly at routes/admin.py:28-29 |
| GET /attachments/<path:filename> | routes/attachments.py:9 `download` | none. routes/attachments.py:11 `send_from_directory` |
| GET /reports/overdue | routes/reports.py:11 `overdue` | services/reports.py:32 `overdue_report` |
| GET /export/tasks.csv | routes/export.py:11 `export_tasks_csv` | services/export.py:24 `tasks_csv` |

Notes:
- routes/tasks.py:51 passes the raw JSON dict as `**data` to the service. Unknown keys are rejected at services/tasks.py:90-92.

## 4. Services

**services/tasks.py** (touches `Task`, `TaskStatus`, `PRIORITIES`, `db.session`; raw SQL in one function)
- `create_task` (:56). Validates via helpers; inserts and commits. Raises ValidationError via :17, :20, :26, :33, :45 (through helpers).
- `get_task` (:70). `db.session.get`. Raises NotFoundError at :74.
- `list_tasks` (:78). Filters by status and priority. Raises ValidationError through :33 and :26.
- `update_task` (:88). Whitelist `UPDATABLE_FIELDS` (:12). Raises ValidationError at :92. Calls get_task (:94, NotFoundError) and the field validators.
- `complete_task` (:111). Sets `TaskStatus.COMPLETED`. Raises NotFoundError via get_task (:113).
- `delete_task` (:119). Raises NotFoundError via get_task (:121).
- `search_tasks` (:126). ORM `ilike` with escaped `%`, `_`, `\`. Raises ValidationError at :132.
- `tasks_with_tag` (:148). Raw SQL via `text()` at :154-157 with bound `:pattern` and `ESCAPE`. Raises ValidationError at :152. Then one `db.session.get` per row (:158).
- Private helpers: `_validate_title` (:15), `_validate_priority` (:24), `_validate_status` (:30, applies LEGACY_ALIASES), `_parse_due_date` (:37), `_clean_tags` (:48).

**services/stats.py** (touches `Task`, `TaskStatus`)
- `task_summary(today=None)` (:15). Loads all tasks (:19) and returns counts, rate, overdue. No errors raised.
- `_is_overdue` (:9), private.

**services/reports.py** (touches `Task`, `TaskStatus`; ORM only)
- `overdue_report(today=None)` (:32). Query at :40-44. Adds `days_overdue` at :50. Raises ValidationError via `_parse_today`.
- `_parse_today` (:12). Raises ValidationError at :19 (format) and :23 (invalid date, caught ValueError at :22).
- `_is_overdue` (:26), private.

**services/export.py** (touches `Task`)
- `tasks_csv()` (:24). Query at :29. Writes CSV with the guard applied to title (:33) and tags (:37). Raises no errors.
- `_guard_formula` (:12), `_join_tags` (:19), private. Constants HEADER (:8), FORMULA_PREFIXES (:9).

## 5. Models

`app/models.py`
- `TaskStatus` (:8): TODO="todo" (:11), IN_PROGRESS="in_progress" (:12), COMPLETED="completed" (:13). ALL (:15). LEGACY_ALIASES={"done": COMPLETED} (:18).
- `PRIORITIES = ("low", "medium", "high")` (:21).
- `Task` (:24), table name `task` (inferred from raw SQL at services/tasks.py:155; no `__tablename__` set).
  - id Integer PK (:27)
  - title String(120), not null (:28)
  - description Text, not null, default "" (:29)
  - status String(20), not null, default TODO (:30)
  - priority String(10), not null, default "medium" (:31)
  - due_date Date, nullable (:32)
  - tags String(200), not null, default "" (:33). Comma-joined.
  - created_at DateTime, not null, default UTC now (:34)
  - `to_dict()` (:36)
- No relationships. No attachment model; attachments are plain files in attachments/.

## 6. Errors

`app/errors.py`
- `AppError(Exception)` (:6), status_code 500 (:9), stores `.message`.
- `ValidationError(AppError)` (:16), status_code 400 (:19).
- `NotFoundError(AppError)` (:22), status_code 404 (:25).
- `register_error_handlers(app)` (:28). Handler at :31-33 returns `{"error": message}` with status_code.
- Non-AppError exceptions (for example TypeError or AttributeError) get no handler and surface as Flask 500s.

## 7. Config settings

`app/config.py`
- `BASE_DIR` (:5). Used only to build ATTACHMENTS_DIR.
- `ATTACHMENTS_DIR` (:7). Used at app/__init__.py:19 and routes/attachments.py:11.

`.env.example`
- `SECRET_KEY` (:2). Read at app/__init__.py:17. Not used anywhere else in app code.
- `ADMIN_TOKEN` (:3). Read at app/__init__.py:18. Used at routes/admin.py:25.
- `MAILER_API_KEY` (:4). Not read by any app code.
- `MAILER_SENDER` (:5). Not read by any app code.

Env vars not in .env.example: DATABASE_URL (app/__init__.py:15) and FLASK_DEBUG (run.py:13).

## 8. Tests

**Fixtures** (`tests/conftest.py`)
- `app` (:9-16). Calls `create_app({"TESTING": True, "SQLALCHEMY_DATABASE_URI": "sqlite:///:memory:"})` (:11). Yields inside `app.app_context()`. Teardown at :14-16 (session remove, drop_all, engine dispose).
- `client` (:19-21). Returns `app.test_client()`.
- `tests/test_security.py:9-12` is an autouse fixture that clears ADMIN_TOKEN and SECRET_KEY from env. `admin_client` (:15-28) builds its own app with ADMIN_TOKEN="test-admin-token".

**Coverage by file**
- test_smoke.py: GET /tasks empty, POST /tasks 201, POST without title 400.
- test_tasks_service.py: services/tasks.py create, get, list, update, complete, delete, legacy "done" alias. No route tests.
- test_search.py: search_tasks service and GET /tasks/search (including 400).
- test_stats.py: task_summary service and GET /stats.
- test_bug17.py: POST /tasks/<id>/complete, GET /stats, GET /tasks?status=completed.
- test_security.py: GET /tasks/tagged (injection, quotes, wildcards); GET /attachments (download, traversal 404); POST /admin/reset (401/403/200); env secret reading.
- test_reports.py: overdue_report service and GET /reports/overdue (including 400).
- test_export.py: tasks_csv service and GET /export/tasks.csv (headers, quoting, formula guard).
- test_guard.py: guard hook only (not Flask).

**Routes with no apparent test** (grep of client calls in tests/):
- GET /tasks/<int:task_id> (routes/tasks.py:44). Service get_task is covered; route is not.
- PATCH /tasks/<int:task_id> (routes/tasks.py:49). Service update_task is covered; route is not.
- DELETE /tasks/<int:task_id> (routes/tasks.py:60). Service delete_task is covered; route is not.
- GET /tasks?priority=... (routes/tasks.py:11-15). Only the status filter is exercised at route level.
- 404 response from AppError at route level is not directly tested, except the 400 paths.
- The AppError base (500) path is not tested.

Blueprint re-registration guards exist in test_reports.py:17-18 and test_export.py:19-20. They are no-ops because create_app already registers these blueprints.

## 9. Notable observations

CLAUDE.md deviations:
- routes/admin.py:28-29 does DB access in a route (`Task.query.delete()` and `db.session.commit()`). Imports at :7-8.
- routes/admin.py:24 and :27 build error JSON by hand, contrary to the errors.py:1 docstring and CLAUDE.md. The `hmac` check is at :26.
- Route handlers lack docstrings: routes/tasks.py:11, :19, :32, :38, :44, :49, :55, :60; routes/stats.py:11; routes/attachments.py:9. The other route handlers have docstrings (reports.py:12, export.py:12, admin.py:21).
- Hardcoded "medium" priority default in three places: routes/tasks.py:24, services/tasks.py:56, models.py:31. No PRIORITIES constant for the default.
- No bare ValueError or Exception raises found in app/ (grep). Services raise the AppError subclasses.
- Public service functions all have docstrings. Status literals are not used in app code (constants used).

Input-validation gaps (by reading, not executed):
- Non-object JSON bodies: routes/tasks.py:22 calls `.get` on the parsed body. A non-empty JSON list would raise AttributeError (500). routes/tasks.py:51 `**data` raises TypeError (500) for a non-empty list.
- routes/tasks.py:51 with a body key named `task_id` collides with the positional argument of services/tasks.py:88, giving a TypeError (500).
- Non-string `description` (services/tasks.py:60 and :98 call `.strip()`) gives an AttributeError (500).
- Non-iterable `tags` (services/tasks.py:53 and :106) gives a TypeError (500).
- No length check on tags, although models.py:33 declares String(200). SQLite does not enforce VARCHAR length.
- Titles and tags are stripped on write (services/tasks.py:18, :53), so leading spaces that would bypass the CSV guard cannot occur through the API.

Security-relevant:
- Admin reset (routes/admin.py:20-30): bearer token only; query-string token is rejected (covered by tests). Comparison uses hmac.compare_digest (:26). If ADMIN_TOKEN is unset, every request gets 403 (`not expected`, :26). No rate limiting. Bulk delete with no confirmation.
- Attachments (routes/attachments.py:9-11): no authentication. Serves any file in the attachments/ directory. Traversal is blocked by send_from_directory (comment :10; tests in test_security.py:72-78). A non-AppError 404 from Werkzeug is HTML, not JSON.
- Task, stats, reports, and export routes have no authentication. GET /export/tasks.csv exports every task.
- Raw SQL at services/tasks.py:154-157 uses bound parameters for the pattern. The LIKE and ESCAPE clause is hardcoded.
- CSV formula guard (services/export.py:9, :12-16) applied to title (:33) and tags (:37). Other columns are enum values, integers, or ISO dates.
- SECRET_KEY is loaded (app/__init__.py:17) but no app code uses it.
- run.py:13 binds to 127.0.0.1 and enables debug only when FLASK_DEBUG=1.

Other surprises:
- docs/SPEC.md (untracked) specifies `GET /reports/calendar?month=YYYY-MM`. No such route exists in routes/reports.py.
- services/tasks.py:133 assigns a local variable named `text`, shadowing the imported `sqlalchemy.text` (services/tasks.py:5) inside search_tasks only.
- services/tasks.py:154-158 issues one extra query per matched row (`db.session.get`).
- DATABASE_URL default is a relative `sqlite:///tasks.db` (app/__init__.py:15). Where that file lands depends on Flask-SQLAlchemy's path handling (not checked).
- app/__init__.py:40-41 runs `db.create_all()` every time the factory runs, including the import in run.py:10.
- Reports and export routes and services were added after the original routes and have their own test files.
