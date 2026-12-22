# Schedule preview

On feature/static-group-schedules, push a commit with [preview] in its subject
to refresh the preview manually. For a refresh without code changes use
`git commit --allow-empty -m "[preview] Refresh from latest scrape"` and push.
GitHub's dispatch UI requires the workflow on the default branch first.

The workflow reads master schedule.json, runs tests, publishes only preview/
and requests a Pages rebuild. If master advances during publication the push
fails safely. Retry with a new refresh commit. For local testing run
`python3 build_preview.py /path/to/disposable-master-checkout` with Jinja2.
Preview history accumulates only on refresh. Each Sunday-dated archive records
the most recent version of that week's plan, not attendance.

For rollout, reconcile master schedule.json with the latest scrape, regenerate
using python generate.py and run python -m unittest before merging. Remove
temporary preview files and the preview workflow when retiring staging.
After merge run Scrape Schedule manually, then verify /groups/amakim/next.txt,
schedule.json and history/ under the same group. The existing hourly job
stages the entire groups directory. Switch clients only after validation.
