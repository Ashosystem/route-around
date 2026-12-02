#!/bin/bash
# Blocks destructive Bash commands that require explicit user confirmation.
# Exit 2 = blocked. Exit 0 = allowed.

input=$(cat)
tool=$(echo "$input" | jq -r '.tool_name // empty')

if [ "$tool" != "Bash" ]; then
  exit 0
fi

command=$(echo "$input" | jq -r '.tool_input.command // empty')

block() {
  local reason="$1"
  echo "BLOCKED by destructive-guard: $reason" >&2
  echo "Confirm with the user before proceeding." >&2
  exit 2
}

# git force push
if echo "$command" | grep -qE 'git push.*(--force|-f)'; then
  block "git force push would overwrite remote history"
fi

# rm -rf outside safe temp paths (require rm command + -rf or -fr flag)
if echo "$command" | grep -qE '\brm\b.+-(rf|fr)\b|\brm\b.+-r.+-f\b|\brm\b.+-f.+-r\b'; then
  if ! echo "$command" | grep -qE '(/tmp|/var/tmp|/dev/shm)'; then
    block "rm -rf outside /tmp — risk of irreversible data loss"
  fi
fi

# Stopping/disabling the claude agent service
if echo "$command" | grep -qE 'systemctl\s+(stop|disable|mask)\s+claude'; then
  block "systemctl stop/disable on claude service would take down this agent"
fi

# SQL DROP
if echo "$command" | grep -qiE 'DROP\s+(TABLE|DATABASE|SCHEMA)'; then
  block "SQL DROP statement — irreversible"
fi

# Disk-level writes
if echo "$command" | grep -qE 'dd\s+if=|mkfs\.'; then
  block "disk-level write operation"
fi

exit 0
