# Feature spec: Reports

Two new read-only endpoints for the team dashboard. They are independent of each other and can be
built in parallel. Neither one changes the database schema.

## Part A: Overdue report

`GET /reports/overdue`

1. Optional query parameter `today` in `YYYY-MM-DD` format. If it is missing, use the server's
   current date. If it is present but not a valid date, return 400 with the usual JSON error body.
2. A task is overdue when it has a due date, the due date is before `today`, and its status is not
   `completed`.
3. A task due on `today` itself is not overdue.
4. Sort the overdue tasks by due date, oldest first. Break ties by task id, lowest first.
5. Response body:

       {"today": "2026-11-18", "count": 2, "tasks": [ ... ]}

   Each item in `tasks` is the task's normal JSON (`Task.to_dict()`) plus one extra field,
   `days_overdue`: the number of whole days between the due date and `today`.

## Part B: CSV export

`GET /export/tasks.csv`

1. Respond with status 200, content type `text/csv`, and the header
   `Content-Disposition: attachment; filename="tasks.csv"`.
2. The first row is the header row: `id,title,status,priority,due_date,tags`.
3. Then one row per task, ordered by task id.
4. `due_date` is written as `YYYY-MM-DD`, or left empty when a task has no due date.
   `tags` are joined with `;` (for example `home;urgent`).
5. Use Python's `csv` module so that commas, double quotes and line breaks inside a title are
   quoted correctly.
6. Security: a spreadsheet treats a cell that starts with `=`, `+`, `-` or `@` as a formula. Any
   text field (`title` or `tags`) whose value starts with one of those characters must be written
   with a single quote (`'`) in front of it. For example the title `=HYPERLINK("http://x")` is
   written as `'=HYPERLINK("http://x")`.

## Shared files

Both parts need their blueprint registered in `app/__init__.py`, and both should be listed in the
API table in `README.md`. Those two files are shared: decide in the plan who edits them.
