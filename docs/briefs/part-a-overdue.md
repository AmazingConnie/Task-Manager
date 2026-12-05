# Delegation brief: Overdue report (Part A)

You are working in your own git worktree of a small Flask + SQLAlchemy task-manager API. Read `CLAUDE.md` and `docs/feature-spec.md` first. Create and work on branch `feature/reports-overdue`.

## Task
Implement `GET /reports/overdue` per Part A of `docs/feature-spec.md`. Only Part A, not Part B.

## Files you own
- `app/services/reports.py` (create): public function `overdue_report(today=None)` that returns the response dict. Services do all DB access.
- `app/routes/reports.py` (create): it must expose exactly `bp = Blueprint("reports", __name__, url_prefix="/reports")` with `@bp.get("/overdue")`. A thin handler parses the `today` query param and calls the service.
- `tests/test_reports.py` (create)

## Do NOT modify
- `app/__init__.py` and `README.md`: the orchestrator registers your blueprint and documents it after merge.
- `app/services/export.py`, `app/routes/export.py`, `tests/test_export.py` (another builder owns them).
- `tests/conftest.py`, and every other existing file (including `app/services/stats.py`, `app/services/tasks.py`, `app/models.py`, `app/errors.py`).

## Conventions
- Raise `ValidationError` from `app/errors.py` for a bad `today` (message should mention `today`). Never raise bare `ValueError`/`Exception`. Catch the parse error and re-raise as ValidationError.
- Use `TaskStatus.COMPLETED` from `app/models.py`, not string literals.
- Docstrings on every public function (route handler included).
- The overdue rule matches `_is_overdue` in `app/services/stats.py`; reimplement it in your service; don't edit stats.py.
- Each item in `tasks` is `Task.to_dict()` plus `days_overdue` (int).

## Testing your route before the blueprint is registered
Your blueprint is not registered in `create_app` yet. In `tests/test_reports.py`, use a local fixture that registers it only when it is missing, so the tests pass both now and after integration:
```python
@pytest.fixture
def rclient(app):
    if "reports" not in app.blueprints:
        app.register_blueprint(bp)
    return app.test_client()
```
Use the existing `app` fixture from `tests/conftest.py` (in-memory SQLite). Create tasks directly via the model + `db.session` or via `app.services.tasks.create_task`.

## Acceptance criteria (Part A rules 1–5)
1. Optional `today` (YYYY-MM-DD). If it's missing, use the server's current date. If it's invalid, return 400 with the usual `{"error": ...}` body.
2. A task is overdue when it has a due_date, the due_date < today, and its status != completed.
3. A task due on `today` is not overdue.
4. Sort by due_date ascending, then id ascending.
5. Body: `{"today": "YYYY-MM-DD", "count": N, "tasks": [...]}`. Each task is `to_dict()` plus `days_overdue` = whole days between due_date and today.

Tests must cover: today missing (server date), invalid today → 400 with an error key, no due date excluded, completed excluded, due == today excluded, the sort (including a tie on due_date broken by id), count, today echoed, and days_overdue values. Include a service-level test of `overdue_report` plus route tests.

## Verification
Run `pytest -q` and `ruff check .` (and `ruff format .` on your files). Report complete only when every test passes, including your new ones. Commit your work on branch `feature/reports-overdue` with a message that names the task, ending with:

Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>

In your final report, give the branch name, the commit hash, the files changed, and the pytest summary line.
