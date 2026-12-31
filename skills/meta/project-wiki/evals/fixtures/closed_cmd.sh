#!/bin/sh
# cmd (Command Code) for a trial run: it can read and write the folder of its run, <run>.logs, cmd's own folder and the keychain
# with its login, and nothing else in your home folder or in /tmp (it can read Python from uv). Give it to cmd_turn.py as --cmd,
# with --dir <run>/project and --out <run>.logs/<name>.log. macOS only (sandbox-exec).
run=$(cd "$PWD/.." && pwd -P) || exit 1
export AGENTS_HOME="$run/.agents" # no skills of yours
export TMPPREFIX="$run/.zsh" # zsh keeps a here-document here; its usual place, /tmp, is closed
export GIT_CONFIG_GLOBAL=/dev/null # git stops when it may not read ~/.gitconfig
export GIT_CONFIG_COUNT=2 GIT_CONFIG_KEY_0=core.excludesFile GIT_CONFIG_VALUE_0=/dev/null GIT_CONFIG_KEY_1=core.attributesFile GIT_CONFIG_VALUE_1=/dev/null
own="(subpath \"$run\") (subpath \"$run.logs\") (subpath \"$HOME/.commandcode\") (subpath \"$HOME/Library/Keychains\")"
readable="(subpath \"$HOME/.local/share/uv\") (subpath \"$HOME/.local/bin\") (literal \"$HOME/Library/Preferences/com.apple.security.plist\")"
exec sandbox-exec -p "(version 1)
(allow default)
(deny file-read-data file-write* (subpath \"$HOME\") (subpath \"/private/tmp\"))
(allow file-read-data file-write* $own)
(allow file-read-data $readable)" cmd "$@"
