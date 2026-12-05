#!/usr/bin/env python3
"""PreToolUse guard for Claude Code.

Reads the hook event as JSON on stdin. Exits 2 with a reason on stderr to block the tool call;
exits 0 to let the normal permission rules decide.
"""

import json
import os
import re
import sys

# .env and .env.<anything>, except .env.example
SECRET_FILE = re.compile(r"(^|/)\.env(\.(?!example$)[\w.-]+)?$")

BASH_RULES = [
    (re.compile(r"\.env(?!\.example)\b"), "commands that touch .env files are blocked"),
    (re.compile(r"\b(curl|wget|nc|ncat)\b"), "network tools are blocked; ask the user instead"),
    (
        re.compile(r"\brm\s+-[a-zA-Z]*[rR][a-zA-Z]*f|\brm\s+-[a-zA-Z]*f[a-zA-Z]*[rR]"),
        "recursive force delete is blocked",
    ),
    (re.compile(r"\bgit\s+push\b.*(\s--force\b|\s-f\b)"), "force push is blocked"),
]


def check(event):
    """Return a reason string if the tool call must be blocked, else None."""
    tool = event.get("tool_name", "")
    tool_input = event.get("tool_input") or {}
    if tool in ("Read", "Edit", "Write"):
        path = str(tool_input.get("file_path", "")).replace("\\", "/")
        if SECRET_FILE.search(path):
            return f"Blocked: {tool} of {os.path.basename(path)}; secret files are off-limits"
    elif tool == "Bash":
        command = str(tool_input.get("command", ""))
        for pattern, message in BASH_RULES:
            if pattern.search(command):
                return f"Blocked: {message}"
    return None


def main():
    try:
        event = json.load(sys.stdin)
    except json.JSONDecodeError:
        print("guard.py: could not parse the hook input; blocking to be safe", file=sys.stderr)
        return 2
    reason = check(event)
    if reason:
        print(reason, file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
