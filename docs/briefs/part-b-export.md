# Delegation brief: CSV export (Part B)

You are working in your own git worktree of a small Flask + SQLAlchemy task-manager API. Read `CLAUDE.md` and `docs/feature-spec.md` first. Create and work on branch `feature/export-csv`.

## Task
Implement `GET /export/tasks.csv` per Part B of `docs/feature-spec.md`. Only Part B, not Part A.

## Files you own
- `app/services/export.py` (create): a public function such as `tasks_csv()` that returns the CSV text. Services do all DB access.
- `app/routes/export.py` (create): it must expose exactly `bp = Blueprint("export", __name__, url_prefix="/export")` with `@bp.get("/tasks.csv")`. A thin handler calls the service and returns a Response with the right mimetype and headers.
- `tests/test_export.py` (create)

## Do NOT modify
- `app/__init__.py` and `README.md`: the orchestrator registers your blueprint and documents it after merge.
- `app/services/reports.py`, `app/routes/reports.py`, `tests/test_reports.py` (another builder owns them).
- `tests/conftest.py`, and every other existing file (including `app/models.py`, `app/services/tasks.py`).

## Conventions
- Never raise bare `ValueError`/`Exception`; use `app/errors.py` types if you need errors.
- Docstrings on every public function (route handler included).
- In the DB, `Task.tags` is a comma-joined string (`to_dict()` splits it into a list). Rejoin the non-empty tags with `;`.

## Testing your route before the blueprint is registered
Your blueprint is not registered in `create_app` yet. In `tests/test_export.py`, use a local fixture that registers it only when it is missing, so the tests pass both now and after integration:
```python
@pytest.fixture
def eclient(app):
    if "export" not in app.blueprints:
        app.register_blueprint(bp)
    return app.test_client()
```
Use the existing `app` fixture from `tests/conftest.py` (in-memory SQLite). Create tasks directly via the model + `db.session` or via `app.services.tasks.create_task`. Note that `create_task` may validate or strip titles: to test titles that start with `=`, `+`, `-` or `@`, or that contain newlines, insert via the model directly if needed.

## Acceptance criteria (Part B rules 1–6)
1. Status 200, content type `text/csv`, header `Content-Disposition: attachment; filename="tasks.csv"`.
2. The first row is `id,title,status,priority,due_date,tags`.
3. One row per task, ordered by id.
4. due_date is `YYYY-MM-DD`, or empty when there is none. Tags are joined with `;` (e.g. `home;urgent`).
5. Use Python's `csv` module so commas, double quotes and line breaks in titles are quoted correctly.
6. Security: any text field (`title` or `tags`, meaning the joined tags string) whose value starts with `=`, `+`, `-` or `@` gets a leading `'`. Example: `=HYPERLINK("http://x")` → `'=HYPERLINK("http://x")`.

Tests must cover: status, content type, the exact Content-Disposition, the header row, id ordering, empty vs dated due_date, `;`-joined tags, and commas, quotes and newlines in titles (parse the body back with `csv.reader` and compare). Cover the formula guard for each of `=`, `+`, `-`, `@` on title and on tags, plus a negative case where a normal title is unchanged. Include a service-level test plus route tests.

## Verification
Run `pytest -q` and `ruff check .` (and `ruff format .` on your files). Report complete only when every test passes, including your new ones. Commit your work on branch `feature/export-csv` with a message that names the task, ending with:

Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>

In your final report, give the branch name, the commit hash, the files changed, and the pytest summary line.
