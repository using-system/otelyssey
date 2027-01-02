# When a submission does not move

`123` is the submission's number. Read its comments (`gh issue view 123 --comments`), then the runs
since its creation. A `skipped` run is normal: each label starts every workflow.

```bash
gh run list --created ">=$(gh issue view 123 --json createdAt --jq .createdAt)" --limit 60 --json databaseId,workflowName,status,conclusion,createdAt --jq '.[]|[.databaseId,.workflowName,.status,.conclusion,.createdAt]|@tsv'
gh run view RUN --log-failed | tail -40
gh api 'repos/using-system/otelyssey/issues/123/comments?per_page=100' --jq 'map(select(.user.login=="otelyssey-bot[bot]"))|last|.created_at'
```

- **`under-review`**: answer in one comment with facts: a file and its line, or the page that documents the
  OpenTelemetry ingestion and its passage. Write it to a file, then
  `gh issue comment 123 --body-file "$W/answer.md"`: it starts the review again. The label stays while the review reads:
  wait for a newer comment by `otelyssey-bot[bot]` (the last command) or a ruling's label, 15 minutes at most, before
  anything else. One question and one answer make a round; give up after two.
- **`needs-changes`**: if the URL is wrong, edit the issue's body, the intake runs again. An error in the
  plugin is its author's: give up, and journal it as `recheck` with what it needs.
- **`infra-error` or a failed run**: `gh run rerun RUN`, twice at most.
- **No movement** and no run in progress: re-run the intake's run, it sets its label again and starts the
  review. With `admissible` on the issue, re-run the admission's.
- **The admission failed, its pull request open**: read its `ci`, never merge it by hand. If the failure
  is transient, `gh pr close PR --delete-branch`, then re-run the admission.
- **The record is on `main`, not its page**: `gh workflow run nightly.yml` rebuilds the pages. Then close
  the issue as completed.
- **The same failure again** is a defect of the pipeline: fix it with its own issue and pull request,
  under AGENTS.md. The fix never loosens a check. A re-run keeps the old code: give up this submission and open a
  new one.

Someone else's submission whose admission is stuck also blocks yours: re-run its failed run or its admission, nothing else.

To give up, wait until no review nor admission run is in progress on the issue, close its admission pull request if one
is open, then `gh issue close 123 --reason 'not planned'`. No comment, then or later: while `format-ok` is there, a
comment by the issue's author starts the review again, even on a closed issue, and it could end in an admission. The
reason goes in the report only.
