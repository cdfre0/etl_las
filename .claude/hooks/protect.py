#!/usr/bin/env python3
"""PreToolUse hook: stop agents from changing the spec, the acceptance tests or these rules.

Exit code 2 blocks the tool call and shows the message to the agent.
The Bash check is a best effort. scripts/verify.sh is the backstop: it compares the protected
files with the version a human approved.
"""
import json
import os
import re
import sys

PROTECTED = ("docs/SPEC.md", "tests/acceptance", "scripts/verify.sh",
             ".claude/settings.json", ".claude/hooks")
WRITES = re.compile(
    r">|\b(rm|mv|cp|tee|touch|truncate|chmod|ln|dd|patch|install|unlink)\b"
    r"|\bsed\b.*\s-\w*i|\bperl\b.*\s-\w*i|\b(python3?|node|ruby)\b.*(-c|<<|\s-(\s|$))"
    r"|\bgit\s+(checkout|restore|reset|rm|mv|apply|stash)\b", re.S)
# Harmless redirections that would otherwise look like writes.
HARMLESS = re.compile(r"\d?>&\d|&?\d?>\s*/dev/null")


def block(reason: str) -> None:
    print(f"Blocked: {reason} If this seems wrong, record it in docs/BLOCKED.md.", file=sys.stderr)
    sys.exit(2)


def main() -> None:
    event = json.load(sys.stdin)
    tool_input = event.get("tool_input", {})
    root = os.path.realpath(os.environ.get("CLAUDE_PROJECT_DIR") or event["cwd"])

    if event["tool_name"] == "Bash":
        command = tool_input.get("command", "")
        if "lfb_key.p8" in command:
            block("the private key must not be used directly; the scripts read it through .env.")
        if re.search(r"\bgit\s+(tag|update-ref)\b.*phase0-approved", command, re.S):
            block("only a human may create or move the approval tag.")
        if re.search(r"\bgit\b.*\bpush\b.*\b(main|master)\b", command):
            block("never push to main.")
        if any(p in command for p in PROTECTED) and WRITES.search(HARMLESS.sub("", command)):
            block("this command could change a file that needs human approval.")
        return

    path = tool_input.get("file_path") or tool_input.get("notebook_path") or ""
    relative = os.path.relpath(os.path.realpath(path), root)
    if any(relative == p or relative.startswith(p + "/") for p in PROTECTED):
        block(f"{relative} may only be changed by a human.")


if __name__ == "__main__":
    main()
