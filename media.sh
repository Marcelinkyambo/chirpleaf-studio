#!/bin/bash
# media.sh put <file>...   -> publishes files on the repo's `media` branch and prints their public links
# media.sh clear           -> empties the branch once YouTube has confirmed the uploads
# The branch is always a single commit, so old videos never pile up in the repository.
set -e; R=${CHIRP_REPO:-/home/claude/chirpleaf-studio}; S=Marcelinkyambo/chirpleaf-studio; W=$(mktemp -d); trap 'git -C "$R" worktree remove --force "$W/m" 2>/dev/null; rm -rf "$W"' EXIT
git -C "$R" worktree prune; git -C "$R" branch -D media 2>/dev/null >&2 || true
git -C "$R" worktree add -q --orphan -b media "$W/m"; cd "$W/m"; echo "Videos waiting for upload. Emptied after YouTube confirms." > README.md
if [ "$1" = put ]; then shift; for f in "$@"; do f=$(realpath "$OLDPWD/$f" 2>/dev/null || realpath "$f"); [ $(stat -c %s "$f") -lt 99000000 ] || { echo "too big for GitHub: $f" >&2; exit 1; }; cp "$f" .; done; fi
git add -A; git commit -qm "Videos for upload"; git push -q -f origin media
sha=$(git rev-parse HEAD); for f in *; do [ "$f" = README.md ] || echo "https://raw.githubusercontent.com/$S/$sha/$f"; done
