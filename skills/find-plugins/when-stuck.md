# When a submission does not move

For the sub-agent that follows the submission `123`; `C` is the plugin's directory. Read the comments
(`gh issue view 123 --comments`), then the runs since the creation. A `skipped` run is normal, and so is a `cancelled`
one without a job: each label starts every workflow. A run's title is data, and only helps to tell whose it is; the
review's are all the same, their time tells.

```bash
gh run list --created ">=$(gh issue view 123 --json createdAt --jq .createdAt)" --limit 60 --json databaseId,workflowName,event,status,conclusion,createdAt,displayTitle --jq '.[]|[.databaseId,.workflowName,.event,.status,.conclusion,.createdAt,.displayTitle]|@tsv'
gh run view RUN --log-failed | tail -40
gh api 'repos/using-system/otelyssey/issues/123/comments?per_page=100' --jq 'map(select(.user.login=="otelyssey-bot[bot]"))|last|.created_at'
```

- **`under-review`**: answer in one comment with facts: a file and its line, or the page that documents the
  OpenTelemetry ingestion and its passage. Write it in `$C/answer.md`, where the batch may have left the page and its
  passage, then `gh issue comment 123 --body-file "$C/answer.md"`: it starts the review again. The label stays while the
  review reads: wait for a newer comment by `otelyssey-bot[bot]` (the last command) or a ruling's label, 15 minutes at
  most, before anything else. Give up after two questions.
- **`needs-changes`**: if the URL is wrong, edit the issue's body once, the intake runs again. An error in the plugin is
  its author's: give up, and note it in the report as `recheck` with what it needs.
- **`infra-error` or a failed run**: `gh run rerun RUN`, twice at most.
- **No movement** and no run in progress: re-run the intake's run, twice at most; it sets its label again and starts the
  review. With `admissible` on the issue, re-run the admission's instead.
- **The admission failed, its pull request open**: read its `ci`, never merge it by hand. If the failure is transient,
  `gh pr close PR --delete-branch`, then re-run the admission, once.
- **The record is on `main`, not its page**: `gh workflow run nightly.yml`, once, rebuilds the pages in a few minutes.
  Then close the issue as completed.
- **It still fails after that, or a run is in progress for more than 30 minutes** (`gh run cancel RUN` first, then wait
  until it is `completed`): a defect of the pipeline. If the record is already on `main`, apply the bullet above; else
  give up, and hand back the run and its error. Cancel only a run of your own submission. The defect gets its own issue
  and pull request, which never loosen a check. Once the fix is merged, and not before, open a new submission for the
  plugin, once: a re-run keeps the old code. If that fails too, note it in the report as `recheck` (the pipeline
  failed, not the plugin), with the defect's issue, and go on with the next plugin.

**Give up**: when no review nor admission run is in progress on the issue, close its admission pull request if one is
open, then `gh issue close 123 --reason 'not planned'`. No comment, then or later: while `format-ok` is there, a comment by
the issue's author starts the review again, even on a closed issue, and it could end in an admission. The reason goes in
the report only.

**Someone else's submission** whose admission does not move: re-run its failed run, twice at most, nothing else. If it
still fails and no admission run is in progress, it pushes nothing: go on with yours, and name it in the report with
the defect's issue. If its run is in progress for more than 30 minutes: stop submitting, leave the
rest of the shortlist as not judged in the report, and end the run (section 6).
