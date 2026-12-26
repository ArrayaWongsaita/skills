#!/bin/sh
# opencode for a trial run: it can read and write the folder of its run and opencode's own folders, and nothing else in your
# home folder or in /tmp. Give it to opencode_turn.py as --opencode, with --dir <run>/project. macOS only (sandbox-exec).
#
# Without it a run proves nothing: in a first baseline the worker searched the home folder, found the design of this skill
# and followed it. --standalone matters, because the usual background service would run the commands outside the sandbox.
run=$(cd "$PWD/.." && pwd -P) || exit 1
command=$1
shift
export OPENCODE_DISABLE_CLAUDE_CODE=1 # no instructions or skills of yours
export TMPPREFIX="$run/.zsh" # zsh keeps a here-document here; its usual place, /tmp, is closed
export GIT_CONFIG_GLOBAL=/dev/null # git stops when it may not read ~/.gitconfig
export GIT_CONFIG_COUNT=2 GIT_CONFIG_KEY_0=core.excludesFile GIT_CONFIG_VALUE_0=/dev/null GIT_CONFIG_KEY_1=core.attributesFile GIT_CONFIG_VALUE_1=/dev/null
own="(subpath \"$run\") (subpath \"$HOME/.local/share/opencode\") (subpath \"$HOME/.local/state/opencode\")
  (subpath \"$HOME/.cache/opencode\") (subpath \"$HOME/.config/opencode\")"
exec sandbox-exec -p "(version 1)
(allow default)
(deny file-read-data file-write* (subpath \"$HOME\") (subpath \"/private/tmp\"))
(allow file-read-data file-write* $own)" opencode "$command" --standalone "$@"
