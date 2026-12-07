# Plan: Calendar feature (docs/SPEC.md)

Two builders work in parallel: Builder A builds Part A (`GET /reports/calendar`), Builder B builds
Part B (`GET /export/tasks.ics`). This session is the orchestrator.

Facts from `docs/CODEMAP.md` behind this split:
- Blueprints are registered only in `app/__init__.py:25-37`. The existing `/reports` and `/export`
  modules (`app/routes/reports.py`, `app/routes/export.py`) are not edited (SPEC "Shared files").
- Flask blueprint names must be unique, but two blueprints may share a `url_prefix`.
- Existing tests register a blueprint with a guard (`test_reports.py:17-18`,
  `test_export.py:19-20`): `if "<name>" not in app.blueprints: app.register_blueprint(bp)`. The
  guard keeps the tests passing after `create_app` registers the blueprint.
- Reusable code: `Task` and `Task.to_dict()` (`app/models.py:24,36`), `ValidationError`
  (`app/errors.py:16`), `db` (`app/extensions.py`).
- The new module names avoid `calendar.py` so nobody confuses them with the standard library
  `calendar` module (Builder A may use `calendar.monthrange`).

## 1. Ownership table

| File | Status | Owner |
|---|---|---|
| `app/services/calendar_report.py` | new | Builder A |
| `app/routes/calendar_report.py` (blueprint name `calendar_report`, `url_prefix="/reports"`, route `GET /calendar`) | new | Builder A |
| `tests/test_calendar_report.py` | new | Builder A |
| `app/services/ical_export.py` | new | Builder B |
| `app/routes/ical_export.py` (blueprint name `ical_export`, `url_prefix="/export"`, route `GET /tasks.ics`) | new | Builder B |
| `tests/test_ical_export.py` | new | Builder B |
| `app/__init__.py` | changed | Orchestrator |
| `README.md` | changed | Orchestrator |
| `tests/test_integration.py` | new | Orchestrator |
| `docs/PLAN.md`, `docs/SPEC.md`, `docs/CODEMAP.md` | new or changed | Orchestrator |
| `docs/briefs/part-a-calendar.md`, `docs/briefs/part-b-ical.md` | new | Orchestrator |

Nobody changes these files: `tests/conftest.py`, `app/models.py`, `app/errors.py`,
`app/extensions.py`, `app/routes/reports.py`, `app/routes/export.py`, `app/services/reports.py`,
`app/services/export.py`, `requirements.txt`, `pyproject.toml`.

Rules for both builders (from CLAUDE.md):
- Routes stay thin: they parse the query, call the service and return the response.
- All database access goes in the service and uses the ORM.
- Bad input raises `ValidationError`.
- Every public function has a docstring.
- Tests go in the same commit as the code.
- Each test file registers its own blueprint on the `app` fixture with the
  `not in app.blueprints` guard, and defines any extra fixture locally.

## 2. Interface between the parts

None. Part A and Part B share no code, and neither one imports the other. Both only read existing
shared code (`Task`, `Task.to_dict`, `ValidationError`, `db`), which nobody edits.

The only contract is with the orchestrator. Each builder exposes `bp` from its route module, with
the blueprint name and prefix given in the table above. `app/__init__.py` imports and registers it.

## 3. Merge order and orchestrator steps

Before the builders start (on `main`):
1. Commit `docs/SPEC.md`, `docs/CODEMAP.md`, `docs/PLAN.md` and the two briefs (written from
   `docs/brief-template.md`).
2. Launch Builder A and Builder B in parallel. Each works on its own branch and worktree
   (`feature/calendar-report`, `feature/ical-export`), cut from that commit.
3. On `main`, add `tests/test_integration.py`. It uses the conftest `client`, calls
   `/reports/calendar?month=...` and `/export/tasks.ics`, and registers nothing. It fails until
   step 6, so the module is marked `pytest.mark.xfail(strict=True)` to keep `pytest -q` green.

Merge (the builders own different files, so no conflicts are expected):

4. Merge Builder A's branch first (smaller, JSON only). Run `pytest -q`.
5. Merge Builder B's branch. Run `pytest -q`.
6. Edit `app/__init__.py`: import the `bp` objects from `calendar_report` and `ical_export`, and
   register them after `export_bp`. Remove the `pytestmark = pytest.mark.xfail(...)` line from
   `tests/test_integration.py` (with `strict=True`, the tests would otherwise report XPASS as a
   failure).
7. Edit `README.md`: add API rows for `GET /reports/calendar?month=<YYYY-MM>` and
   `GET /export/tasks.ics`.
8. Run `pytest -q` (`test_integration.py` now passes) and `ruff check .`. Run the validator agent
   against `docs/SPEC.md`. Update the routes table in `docs/CODEMAP.md`. Commit.

## 4. Verification

- Each builder: `pytest -q` passes on its branch, including its new test file. The tests cover
  every numbered rule of its part, including the [Security] rules A2, A3, B5 and B6.
- Orchestrator after step 8: the full `pytest -q` run passes, `ruff check .` is clean, and the
  validator report lists no unmet spec rules.
