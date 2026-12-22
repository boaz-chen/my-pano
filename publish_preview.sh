#!/usr/bin/env bash
set -euo pipefail
target=$(cd "$1" && pwd)
test "$target" = "$(git -C "$target" rev-parse --show-toplevel)"
test "$(git -C "$target" rev-parse HEAD)" = "$(git -C "$target" rev-parse origin/master)"
test -z "$(git -C "$target" status --porcelain)"
python3 build_preview.py "$target"
cd "$target"
git add -f -- preview
git diff --cached --quiet && exit 0
git diff --cached --quiet -- . ':(exclude)preview/**' || exit 1
git commit -m "Refresh isolated schedule preview"
git push origin HEAD:master
