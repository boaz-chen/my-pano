#!/usr/bin/env bash
# Run from a clean checkout of production. The caller handles publication.
set -euo pipefail
test -z "$(git status --porcelain --untracked-files=no)"
release=refs/tags/v1.0-before-static-schedules
git rev-parse --verify "$release^{commit}"
test -f generate.py || { echo 'Already on legacy release'; exit 0; }
git restore --source="$release" --staged --worktree -- index.html scrape.py test.js pano-logo.webp
git rm -qr -- app.js style.css groups generate.py templates test_generate.py test_browser.py
# Preserve the latest published data in the shape used by the old site.
python3 - <<'PY'
from pathlib import Path
import json
p = Path("schedule.json")
data = json.loads(p.read_text())
legacy = {key: data[key] for key in ("title", "days", "scraped_at")}
if not legacy["days"] or not any(day["sessions"] for day in legacy["days"]):
    raise ValueError("Refusing an empty rollback schedule")
p.write_text(json.dumps(legacy, ensure_ascii=False, indent=2))
PY
git add schedule.json
node --input-type=module < test.js
git diff --cached --check
