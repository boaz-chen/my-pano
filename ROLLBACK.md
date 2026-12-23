# Restore the previous production site

In GitHub Actions select **Rollback production**, choose **Run workflow**
on master and check the Pages deployment. This restores the original web
assets, scraper and tests from v1.0-before-static-schedules, keeps the latest
schedule in the legacy format and leaves preview files retired. The hourly
job detects the legacy scraper and runs its original tests. The rollback
is a new commit. No force push or history rewrite is needed.

The private ChatGPT Sites deployment is independent. To keep voice lookups
available, restore version 7 of פנו דרך in Sites before rolling back the
website. That version understands both schedule formats. Verify the next run
and full week after Pages finishes publishing.

To inspect the rollback locally, run bash scripts/rollback.sh in a clean
disposable clone with the release tag. The script stages files without pushing.
