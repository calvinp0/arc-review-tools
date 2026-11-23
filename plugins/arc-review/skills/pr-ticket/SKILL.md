---
name: pr-ticket
description: File a GitHub PR as a Jira review ticket in ARC — PR summary, link, author as reporter, reviewer as assignee.
disable-model-invocation: true
---

# PR ticket

Files one ticket per PR, the entry point of the review workflow. Read `../../jira.md` (relative
to this skill's base directory) first: site, statuses, people table, MCP gotchas.

Arguments: one or more PR numbers or URLs, and optionally `reviewer=<github login>`. Without
one, the reviewer is `calvinp0`, or the author's choice if they name someone.

## Steps

### 1. Read the PR

```
gh pr view <N> -R ReactionMechanismGenerator/ARC --json number,title,url,author,state,isDraft,baseRefName,headRefName,additions,deletions,changedFiles,body
```

A `MERGED` or `CLOSED` PR is not filed; report it.

### 2. Skip a PR that already has a ticket

JQL `project = ARC AND labels = "pr-<N>"`. A hit: report its key and status and skip the PR. A
second ticket would split one review history in two.

### 3. Resolve the people

Author and reviewer, each through the people table. The author and the reviewer being the same
person means a self-review: ask who should review it.

### 4. Create the ticket

`createJiraIssue`:

- `issueType` Task, `summary` `PR #<N> – <PR title>`
- `labels` `["pr-review", "pr-<N>"]`
- `assignee` the reviewer's accountId
- `additional_fields` `{"reporter": "<author accountId>"}`
- `description`, markdown: the PR URL on the first line; then `Author`, `Branch`
  (`<head> → <base>`), `Size` (`+<additions> −<deletions>, <changedFiles> files`), `Draft` if it
  is one; then **Summary** with the PR body's opening paragraph verbatim.

If Jira rejects the reporter for lack of the *Modify reporter* permission, create the ticket
without it and say that reviews will be handed back to the filer until an admin grants it.

### 5. Link the PR

`createJiraIssueRemoteIssueLink`, the PR URL, title `PR #<N>`.

### 6. Report

The create response carries status, reporter and assignee: confirm **Awaiting Review**,
reporter = author, assignee = reviewer. Per PR: ticket key and URL, reporter, assignee, or why it
was skipped.
