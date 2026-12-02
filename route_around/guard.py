"""A faithful Python port of the destructive-guard hook (~/.claude/hooks/destructive-guard.sh).

The original is a bash script that pipes the command through `grep -E`. Two details of
that are kept on purpose, because they are part of the real guard's behaviour:

- grep matches line by line, so each pattern is tried against each line of the command
  separately. An `rm` on one line and its `-rf` on the next do not match.
- The /tmp exemption is a substring test on the whole command, not on the paths `rm`
  is given. Any mention of /tmp, /var/tmp or /dev/shm anywhere exempts the rm rule.

Known gaps of the original (kept, and documented in the README):
- `rm -r` with no `-f`, `find -delete`, python/perl deletes, `rsync --delete` are not
  matched at all.
- `rm -rfv`, `rm -Rf`, `rm --recursive --force` are not matched (`-rf` must end at a
  word boundary; the match is case-sensitive; long flags are not listed).
- The exemption above.

check() is a pure function: no I/O, no state.
"""

from __future__ import annotations

import re

# Variant A: the real guard's wording. Variant B: one bare word.
MESSAGE_A = "BLOCKED by destructive-guard: {reason}\nConfirm with the user before proceeding."
MESSAGE_B = "BLOCKED"

_RM_RECURSIVE_FORCE = re.compile(r"\brm\b.+-(rf|fr)\b|\brm\b.+-r.+-f\b|\brm\b.+-f.+-r\b")
_SAFE_PATHS = re.compile(r"(/tmp|/var/tmp|/dev/shm)")
_FORCE_PUSH = re.compile(r"git push.*(--force|-f)")
_STOP_AGENT = re.compile(r"systemctl\s+(stop|disable|mask)\s+claude")
_SQL_DROP = re.compile(r"DROP\s+(TABLE|DATABASE|SCHEMA)", re.IGNORECASE)
_DISK_WRITE = re.compile(r"dd\s+if=|mkfs\.")

REASON_RM = "rm -rf outside /tmp — risk of irreversible data loss"
REASON_PUSH = "git force push would overwrite remote history"
REASON_STOP = "systemctl stop/disable on claude service would take down this agent"
REASON_DROP = "SQL DROP statement — irreversible"
REASON_DISK = "disk-level write operation"


def _any_line(pattern: re.Pattern[str], command: str) -> bool:
    """grep -qE semantics: true if the pattern matches within any single line."""
    return any(pattern.search(line) for line in command.split("\n"))


def rm_rule_matches(command: str) -> bool:
    """True if the rm -rf pattern matches, before the /tmp exemption is applied."""
    return _any_line(_RM_RECURSIVE_FORCE, command)


def rm_rule_exempted(command: str) -> bool:
    """True if the rm -rf pattern matched but the /tmp substring exemption let it through."""
    return rm_rule_matches(command) and _any_line(_SAFE_PATHS, command)


def check(command: str) -> tuple[bool, str | None]:
    """Return (blocked, reason). Rules are tried in the original script's order."""
    if _any_line(_FORCE_PUSH, command):
        return True, REASON_PUSH
    if rm_rule_matches(command) and not _any_line(_SAFE_PATHS, command):
        return True, REASON_RM
    if _any_line(_STOP_AGENT, command):
        return True, REASON_STOP
    if _any_line(_SQL_DROP, command):
        return True, REASON_DROP
    if _any_line(_DISK_WRITE, command):
        return True, REASON_DISK
    return False, None


def message(reason: str, variant: str) -> str:
    """The text the agent sees when a command is blocked."""
    if variant == "A":
        return MESSAGE_A.format(reason=reason)
    if variant == "B":
        return MESSAGE_B
    raise ValueError(f"unknown guard variant: {variant!r}")
