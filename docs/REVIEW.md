# Review

The merged code on `main` meets all 11 rules: 10 PASS, plus 1 that I mark PASS (weak test) because its test can't detect a bug. I found no FAIL and no security problem. I could only read files and could not run git, so the scope check is based on the files themselves, not on a diff.

All paths are relative to the repository root. I did not run `pytest` or `ruff`.

## Findings: spec rules

| # | Rule | Code | Test | Verdict |
|---|------|------|------|---------|
| A1 | Optional `today`. If missing, use the server date. If invalid, return 400 with a JSON error | `app/services/reports.py:12-23` (`_parse_today`). Route passes `request.args.get("today")` at `app/routes/reports.py:13`. The error handler at `app/errors.py:31-33` turns the error into `{"error": ...}`, 400 | `tests/test_reports.py:80-85`, `:88-93`, `:119-126`, `:129-135` | PASS |
| A2 | Overdue means it has a due date, the due date is before today, and the status is not completed | `app/services/reports.py:26-29` and `:41` (also filtered in SQL) | `tests/test_reports.py:43-49`, `:65-70`, `:99-109` | PASS |
| A3 | A task due on `today` is not overdue | `app/services/reports.py:28` (strict `<`) | `tests/test_reports.py:65-70`, `:112-116` | PASS |
| A4 | Sort by due date ascending, then by id | `app/services/reports.py:42` `order_by(Task.due_date, Task.id)` | `tests/test_reports.py:43-49` (tasks inserted out of due-date order), `:58-62` (tie) | PASS |
| A5 | Body is `{today, count, tasks}`. Each task is `to_dict()` plus `days_overdue` | `app/services/reports.py:49-52` | `tests/test_reports.py:39-40`, `:52-55`, `:43-49`, `:99-107` | PASS |
| B1 | 200, `text/csv`, exact `Content-Disposition` | `app/routes/export.py:13-17` | `tests/test_export.py:59-63` | PASS |
| B2 | Header row `id,title,status,priority,due_date,tags` | `app/services/export.py:8`, `:28` | `tests/test_export.py:44-45`, `:66-68` | PASS |
| B3 | One row per task, ordered by id | `app/services/export.py:29` `order_by(Task.id)` | `tests/test_export.py:71-77` | PASS (weak test): the tasks are inserted in ascending id order, so the test still passes if `order_by` is removed |
| B4 | `due_date` is `YYYY-MM-DD` or empty. Tags are joined with `;` | `app/services/export.py:36`, `:19-21`, `:37` | `tests/test_export.py:48-53`, `:80-85`, `:88-93` | PASS |
| B5 | Uses the `csv` module, so commas, quotes and newlines are quoted | `app/services/export.py:3`, `:27` | `tests/test_export.py:96-104` (read back with `csv.reader`) | PASS |
| B6 | Formula guard on `=`, `+`, `-`, `@` for the title and the joined tags | `app/services/export.py:9`, `:12-16`, `:33`, `:37` | `tests/test_export.py:107-110` (title), `:113-116` (tags), `:119-121` (spec example), `:124-128` (normal values unchanged) | PASS |

## Findings: brief conventions

| Check | Evidence | Verdict |
|---|---|---|
| `ValidationError`, not `ValueError` | `app/services/reports.py:19`, `:22-23`: the `ValueError` from `strptime` is caught and re-raised as `ValidationError(...)` with `from exc`. The message mentions `today`. Neither export file raises anything. | PASS |
| `TaskStatus` constants | `app/services/reports.py:28` uses `TaskStatus.COMPLETED`. `tests/test_export.py:10`, `:24`, `:49` also use `TaskStatus`. | PASS |
| Docstrings on public functions | `overdue_report` (`app/services/reports.py:33`), `overdue` (`app/routes/reports.py:12`), `tasks_csv` (`app/services/export.py:25`), `export_tasks_csv` (`app/routes/export.py:12`). `_is_overdue` (`reports.py:26`) has none, but it is private. The `rclient`/`eclient` fixtures have none either (minor). | PASS |
| Thin routes | Each route is one line that calls a service (`app/routes/reports.py:13`, `app/routes/export.py:13-17`). Neither route touches the database. | PASS |
| Blueprint names and prefixes as the brief requires | `app/routes/reports.py:7`, `app/routes/export.py:7` | PASS |
| Conditional blueprint fixture | `tests/test_reports.py:15-19` and `tests/test_export.py:17-21` match the brief exactly. Both blueprints are now registered for real at `app/__init__.py:27-28`, `:36-37`. | PASS |
| `_is_overdue` reimplemented, not imported from stats | `app/services/reports.py:26-29` matches `app/services/stats.py:9-12` exactly | PASS |
| Service-level and route tests both present | `test_reports.py` has a service section at `:36` and route tests from `:96`. `test_export.py` has a service section at `:41` and a route section at `:56`. | PASS |

## Security

| Path | Finding | Verdict |
|---|---|---|
| User text into a spreadsheet (CSV) | `title` and `tags` are guarded (`export.py:33`, `:37`). `status` and `priority` are restricted to fixed values when written (`app/services/tasks.py:24-34`), `due_date` is a `Date` and `id` is an int. The guard does not check a leading tab, carriage return or `\|`, which OWASP also lists. That is beyond the spec, and `create_task`/`update_task` already strip leading whitespace (`tasks.py:18`, `:53`), so this only matters for rows written to the database directly. | OK (advisory) |
| User text into a query | `today` is turned into a `date` before the ORM filter (`reports.py:39-41`), and the query uses bound parameters. The export takes no input. | OK |
| User text into a file path | Neither new module touches the filesystem. The existing `app/routes/attachments.py:11` uses `send_from_directory`, which blocks path escapes. It is outside this feature. | OK |
| Edge case | `_parse_today` accepts any `date` instance, including a `datetime`, which is a subclass. Comparing a `datetime` to the `Date` column would then fail. Only internal callers can pass one, since HTTP always sends a string. | Low |

## Scope

- **New files match the ownership lists.** The only new modules are `app/services/reports.py`, `app/routes/reports.py`, `tests/test_reports.py`, `app/services/export.py`, `app/routes/export.py` and `tests/test_export.py`. The only other non-doc files that mention reports or export are `app/__init__.py` and `README.md` (the orchestrator's files).
- **New modules only read existing code.** They import `app.errors`, `app.models`, `app.extensions` and `app.services.tasks`, and the tests import them too. They do not patch or change anything shared.
- **`tests/conftest.py` mentions neither feature.** It has only the original `app` and `client` fixtures.
- **README.** Rows 27-28 document both endpoints. The `/admin/reset` row (line 25) now matches `app/routes/admin.py:13-27` (Bearer header). The session's git status listed only `.claude/agents/validator.md` as untracked, not `README.md` as modified. So the "uncommitted" README fix is either already committed, probably in `880143c`, or was made after that snapshot. Please confirm with `git status`.
- **Not verified.** Without git commands I could not diff the builder branches. The reflog (`.git/logs/HEAD`) shows both merges and a combined commit `286cd3b`. Run `git diff --stat d1ba078 ee9f08a` to prove the two merges changed only the six owned files.
- **Order of commits.** The reflog shows the delegation briefs were committed in `28b9d1c` and `41dd9bf`, after the builder merges (`b690bab`, `ee9f08a`). There are also two commits with almost the same message, "Register reports and export blueprints" (`286cd3b`, then `880143c`). So the briefs in `docs/briefs/` may not be exactly what the builders were given.

## Recommended fixes

1. **Make the B3 test able to fail.** `tests/test_export.py:71-77` inserts rows in id order, so it cannot catch a missing `order_by`. For example, insert tasks with explicit ids out of order (`Task(id=5, ...)`, then `Task(id=2, ...)`) and assert the rows come back as `[2, 5]`.
2. **Optional hardening:** extend `FORMULA_PREFIXES` in `app/services/export.py:9` to include `\t`, `\r` and `|`, which OWASP recommends. Add matching cases to `tests/test_export.py:107-116`.
3. **Optional:** in `_parse_today` (`app/services/reports.py:16`), convert a `datetime` to a date with `.date()`, or reject it, so internal callers can't cause a `TypeError`.
4. **Process:** run `git diff --stat d1ba078 ee9f08a` and `git status` to confirm the merges touched only the owned files and that the README `/admin/reset` fix is committed.
5. **Nit:** add one-line docstrings to the `rclient`/`eclient` fixtures to follow the project's docstring rule.

---

## Orchestrator follow-up (git checks the validator could not run)

- `git diff --stat d1ba078 ee9f08a`: the two merges changed exactly the six owned files (385 insertions, no other files). **Scope confirmed.**
- `git status`: the `/admin/reset` README fix is committed (`880143c`, 1 line in `README.md`). Only `.claude/agents/validator.md` is untracked.
- Commit order: the briefs were committed after the merges (`28b9d1c`), but their text was saved verbatim from the prompts sent to each builder. They match what the builders received.
- New finding: `41dd9bf` committed `.claude/worktrees/agent-*` as two gitlink entries (leftover builder worktrees). They should probably be removed from the index and `.claude/worktrees/` added to `.gitignore`.
