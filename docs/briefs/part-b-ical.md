# Delegation brief: Part B, iCalendar export

## Task
Build `GET /export/tasks.ics`. It returns every task that has a due date as an all-day event in
an RFC 5545 iCalendar file, written by hand. Only Part B of `docs/SPEC.md`. Do not build Part A
(`/reports/calendar`).

## Files you own
- `app/services/ical_export.py` (new): public function `tasks_ics(now=None)` that returns the
  calendar text. `now` is an optional UTC `datetime` so tests can fix `DTSTAMP`. Keep escaping
  and folding in small helpers (for example `_escape_text`, `_fold_line`).
- `app/routes/ical_export.py` (new): `bp = Blueprint("ical_export", __name__,
  url_prefix="/export")` with a thin `GET /tasks.ics` handler. It calls the service and returns a
  `Response` with the required content type and `Content-Disposition`.
- `tests/test_ical_export.py` (new): service and route tests. Register the blueprint on the
  conftest `app` fixture with this guard:
  `if "ical_export" not in app.blueprints: app.register_blueprint(bp)`.
  Define any extra fixtures in this file.

Reuse `Task` (`app/models.py`) and `db` (`app/extensions.py`). Use only the standard library.

## Do NOT modify
- `app/__init__.py` and `README.md` (the orchestrator registers the blueprint and documents it at merge).
- `tests/conftest.py`, `tests/test_integration.py`, and every other existing test file.
- `app/routes/export.py`, `app/services/export.py`, `app/models.py`, `app/errors.py`,
  `app/extensions.py`.
- `requirements.txt`, `pyproject.toml` (no new dependencies, no iCalendar package).
- Builder A's files: `app/routes/calendar_report.py`, `app/services/calendar_report.py`,
  `tests/test_calendar_report.py`.

## Acceptance criteria
From `docs/SPEC.md` Part B:

1. Status 200, content type `text/calendar; charset=utf-8`, and the header
   `Content-Disposition: attachment; filename="tasks.ics"`.
2. Every line ends with CRLF (`\r\n`), including the last one. The body starts with
   `BEGIN:VCALENDAR`, `VERSION:2.0`, `PRODID:-//task-manager//Calendar Export//EN`, and its last
   line is `END:VCALENDAR`. Make sure Flask does not change the line endings: test against the
   raw `response.data` bytes.
3. One `VEVENT` per task with a due date, ordered by task id. Status does not matter. Tasks with
   no due date are left out. With no such tasks, the body is a valid calendar with no `VEVENT`.
4. Each event has exactly these lines, in this order: `BEGIN:VEVENT`, `UID:task-<id>@task-manager`,
   `DTSTAMP:<UTC YYYYMMDDTHHMMSSZ>`, `DTSTART;VALUE=DATE:<YYYYMMDD>`, `SUMMARY:<escaped title>`,
   `END:VEVENT`. Do not add a `DTEND`. `DTSTAMP` is the same for every event in one export.
5. **[Security]** Escape the title before it goes into `SUMMARY` (RFC 5545 3.3.11), in this order:
   `\` becomes `\\`, then `;` becomes `\;`, then `,` becomes `\,`, then any line break (`\r\n`,
   `\n` or `\r`) becomes the two characters `\n`. Replace `\r\n` before the single characters
   so it becomes one `\n`, not two. Example: `Buy milk, eggs; call Bob\` becomes
   `SUMMARY:Buy milk\, eggs\; call Bob\\`.
6. **[Security]** A title cannot add calendar lines. For the title
   `Lunch\r\nEND:VEVENT\r\nBEGIN:VEVENT\r\nSUMMARY:Injected`, the output has exactly one
   `BEGIN:VEVENT` per task with a due date. No line begins with `SUMMARY:Injected`, and the whole
   title stays on that task's single (possibly folded) `SUMMARY` line. Titles are stripped by the
   API on create, so set the title directly on a `Task` row in the test to keep the inner line
   breaks.
7. Fold any content line longer than 75 octets (UTF-8 bytes, not counting CRLF). Split it into
   pieces of at most 75 octets, with each continuation line starting with one space (the space
   counts toward that line's 75). Never split inside a multi-byte UTF-8 character. Removing every
   `\r\n ` gives the original line back. Test with a long ASCII title and a long multi-byte title
   (for example emoji or `é`).
8. Write the output by hand with standard-library string handling. Add no third-party iCalendar
   package.
9. The endpoint only reads. It does not create, change or delete any row.

Conventions (CLAUDE.md): docstrings on every public function, no bare `ValueError` or
`Exception`, and `ruff check .` clean.

## Verification
Run `pytest -q`. Report complete only when every test passes, including your new ones.
Commit your work on this branch with a message that names the task.
