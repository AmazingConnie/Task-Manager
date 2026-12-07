# Feature spec: Calendar

Two new read-only endpoints that let the team see due dates as a calendar. They are independent of
each other and can be built in parallel. Neither one changes the database schema, and neither one
adds a dependency to the project.

Rules marked **[Security]** are the security rules for each part.

## Part A: Calendar report

`GET /reports/calendar?month=YYYY-MM`

1. The query parameter `month` is required. If it is missing or empty, return 400 with the
   usual JSON error body.

2. **[Security]** `month` must match exactly `YYYY-MM`: four digits, a hyphen, and a two-digit
   month from `01` to `12` (regex `^\d{4}-(0[1-9]|1[0-2])$`). Anything else returns 400 with the
   usual JSON error body. That includes `2026-1`, `2026-13`, `2026-00`, `26-11`, `2026-11-05`,
  `2026/11` and values with leading or trailing spaces. The value is checked before any query runs.

3. **[Security]** The `month` value is never put into a raw SQL string. The date range is
   turned into `date` objects and queried through the ORM or bound parameters. A request such as
  `?month=2026-11' OR '1'='1` returns 400 and changes nothing.

4. A task is in the month when it has a due date and that date falls between the first and
   the last day of the month, both included. Status does not matter, so completed tasks are
   included. Tasks with no due date are never included.

5. The month boundaries are exact. A task due on the last day of the month is included,
   and a task due on the first day of the next month is not. February has 29 days in a leap year 
   (`2028-02` includes `2028-02-29`) and 28 days otherwise.

6. Response body, status 200:

        {"month": "2026-11", "count": 3, "days": [
          {"date": "2026-11-03", "tasks": [ ... ]},
          {"date": "2026-11-18", "tasks": [ ... ]}
        ]}

      `days` lists only the dates that have at least one task, sorted by date with the earliest first.
      `date` is written as `YYYY-MM-DD`. Each item in `tasks` is the task's normal JSON
      (`Task.to_dict()`).

7. Within one day, tasks are sorted by task id, lowest first.

8. `count` is the total number of tasks across all days in the response.

9.  A valid month with no tasks returns 200 with `"count": 0` and `"days": []`.

10. The endpoint only reads. Calling it does not create, change or delete any row.

## Part B: iCalendar export

`GET /export/tasks.ics`

1. Respond with status 200, content type `text/calendar; charset=utf-8`, 
   and the header `Content-Disposition: attachment; filename="tasks.ics"`.

2. Every line ends with CRLF (`\r\n`), including the last one. The body starts with these
   three lines:

        BEGIN:VCALENDAR
        VERSION:2.0
        PRODID:-//task-manager//Calendar Export//EN

   and its last line is `END:VCALENDAR`.

3. Write one `VEVENT` per task that has a due date, ordered by task id. Status does not
 matter. Tasks with no due date are left out. With no such tasks, the body is a valid calendar
  with no `VEVENT`.

4. Each event has exactly these lines, in this order:

       BEGIN:VEVENT
       UID:task-<id>@task-manager
       DTSTAMP:<export time in UTC, YYYYMMDDTHHMMSSZ>
       DTSTART;VALUE=DATE:<due date as YYYYMMDD>
       SUMMARY:<escaped title>
       END:VEVENT

    An all-day event has no `DTEND`. The `DTSTAMP` is the same for every event in one export.

5. **[Security]** The title is escaped before it goes into `SUMMARY`, as RFC 5545 section
   3.3.11 requires. The steps run in this order, backslash first:
     1. `\` becomes `\\`
     2. `;` becomes `\;`
     3. `,` becomes `\,`
     4. A line break (`\r\n`, `\n` or `\r`) becomes the two characters `\n`

   For example, the title `Buy milk, eggs; call Bob\` is written as
  `SUMMARY:Buy milk\, eggs\; call Bob\\`.

6. **[Security]** A title cannot add calendar lines. For the title
  `Lunch\r\nEND:VEVENT\r\nBEGIN:VEVENT\r\nSUMMARY:Injected`, the output still has exactly one
  `BEGIN:VEVENT` per task with a due date. No line of the output begins with `SUMMARY:Injected`,
   and the whole title stays on that task's single (possibly folded) `SUMMARY` line.

7. A content line longer than 75 octets (UTF-8 bytes, not counting the CRLF) is folded. It
   is split into lines of at most 75 octets, and each continuation line starts with one space.
   The split never falls inside a multi-byte UTF-8 character. When the CRLF-plus-space sequences
   are removed, the original line comes back.

8. The output is written by hand with string handling in the standard library. No
   third-party iCalendar package is added.

9. The endpoint only reads. Calling it does not create, change or delete any row.

## Shared files

Each part lives in its own new module with its own blueprint, so neither builder edits the drill's
existing `/reports` or `/export` modules. The exact paths are set in `docs/PLAN.md` after
`docs/CODEMAP.md` is written. The two parts share no code and have no interface between them.

These files are shared, and the orchestrator owns all of them. Neither builder edits them:

- `app/__init__.py`: the orchestrator registers both new blueprints at merge time.
- `README.md`: the orchestrator adds both endpoints to the API table at merge time.
- `tests/conftest.py`: if a builder needs a fixture, it defines it in its own test file.
- `requirements.txt` / `pyproject.toml`: unchanged (see B8).
- The models and migrations: unchanged (no schema change).

Before the blueprints are registered, each builder's tests build a test app and register that
part's blueprint inside its own test file. The orchestrator's `tests/test_integration.py` registers
nothing itself, so it fails until the merge.
