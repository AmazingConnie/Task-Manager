# task-manager (Week 11 starter)

COMP.4600/5300 AI Agents with Claude Code. Starter code for the Week 11 drill. The feature to build is in docs/feature-spec.md.

## Setup

    python3 -m venv .venv
    source .venv/bin/activate        # Windows: .venv\Scripts\activate
    pip install -r requirements.txt
    pytest -q

## API

| Method | Path | What it does |
| --- | --- | --- |
| GET | /tasks | List tasks. Optional query parameters: status, priority |
| POST | /tasks | Create a task. JSON body: title (required), description, priority, due_date, tags |
| GET | /tasks/<id> | Get one task |
| PATCH | /tasks/<id> | Update fields of a task |
| POST | /tasks/<id>/complete | Mark a task as finished |
| DELETE | /tasks/<id> | Delete a task |
| GET | /tasks/search?q=<text> | Search titles and descriptions |
| GET | /tasks/tagged?tag=<tag> | Tasks with a given tag |
| GET | /stats | Counts by status, completion rate, overdue count |
| POST | /admin/reset | Delete every task (admin only). Send the admin token in an `Authorization: Bearer <token>` header |
| GET | /attachments/<filename> | Download an attached file |
| GET | /reports/overdue?today=<YYYY-MM-DD> | Overdue tasks, oldest first, with days_overdue |
| GET | /export/tasks.csv | Download all tasks as CSV |
| GET | /reports/calendar?month=<YYYY-MM> | Tasks due in that month, grouped by due date |
| GET | /export/tasks.ics | Download tasks with a due date as an iCalendar file |
