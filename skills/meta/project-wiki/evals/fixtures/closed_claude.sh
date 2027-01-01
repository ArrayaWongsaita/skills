#!/bin/sh
# claude for a trial run: it reads and writes the folder of its run, and of your home folder only what claude needs to start and
# log in. No settings, CLAUDE.md, skills, plugins, memory or earlier sessions of yours. macOS only (sandbox-exec).
run=$(cd "$PWD/.." && pwd -P) || exit 1
export TMPPREFIX="$run/.zsh" TMPDIR="$run/.tmp" CLAUDE_CODE_TMPDIR="$run/.tmp"
mkdir -p "$run/.tmp"
export GIT_CONFIG_GLOBAL=/dev/null
export GIT_CONFIG_COUNT=2 GIT_CONFIG_KEY_0=core.excludesFile GIT_CONFIG_VALUE_0=/dev/null GIT_CONFIG_KEY_1=core.attributesFile GIT_CONFIG_VALUE_1=/dev/null
export CLAUDE_CODE_DISABLE_AUTO_MEMORY=1 DISABLE_AUTOUPDATER=1 DISABLE_TELEMETRY=1
exec sandbox-exec -p "(version 1)
(allow default)
(deny file-read-data file-write* (subpath \"$HOME\") (subpath \"/private/tmp\"))
(allow file-read-data file-write* (subpath \"$run\") (literal \"$HOME/.claude.json\") (regex #\"^$HOME/\\.claude\\.json\\..*\") (subpath \"$HOME/Library/Keychains\"))
(allow file-read-data file-write* (subpath \"$HOME/.claude\"))
(deny file-read-data (subpath \"$HOME/.claude/projects\") (subpath \"$HOME/.claude/skills\") (subpath \"$HOME/.claude/plugins\") (subpath \"$HOME/.claude/rules\") (subpath \"$HOME/.claude/agents\") (literal \"$HOME/.claude/CLAUDE.md\") (literal \"$HOME/.claude/history.jsonl\"))
(allow file-read-data (subpath \"$HOME/.local/share/claude\") (subpath \"$HOME/.local/bin\") (subpath \"$HOME/.local/share/uv\") (literal \"$HOME/Library/Preferences/com.apple.security.plist\"))" \
claude "$@"
