#!/usr/bin/env sh
set -eu
root=$(CDPATH='' cd -- "$(dirname -- "$0")" && pwd)
# Git Bash may resolve python3 to the Windows Store launcher.
case "$(uname -s)" in
    MINGW*|MSYS*|CYGWIN*) exec python "$root/tools/install_skills.py" "$@" ;;
esac
if command -v python3 >/dev/null 2>&1; then
    exec python3 "$root/tools/install_skills.py" "$@"
fi
exec python "$root/tools/install_skills.py" "$@"
