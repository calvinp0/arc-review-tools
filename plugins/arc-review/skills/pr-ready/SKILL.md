---
name: pr-ready
description: Tell the reviewer a PR is ready for re-review — moves its Jira ticket to Ready for Re-Review and hands it to the reviewer.
disable-model-invocation: true
---

# PR ready for re-review

For the PR author, after pushing fixes for a review. Read `../../jira.md` (relative to this
skill's base directory) first.

Arguments: one or more PR numbers or URLs.

## Steps

### 1. Find the ticket

JQL `project = ARC AND labels = "pr-<N>"`. It must be in **Changes Request**. Any other status:
report it and stop for that PR. Awaiting Review and In Review mean the review has not been
posted; Approved for Main, Approved for Stack and both Merged statuses mean there is nothing
to re-review.

### 2. Name the reviewer

From the ticket's changelog (`listJiraIssueChangelogs`), the person who made the latest move to
**Changes Request**.

### 3. Check there is something new

`gh api repos/ReactionMechanismGenerator/ARC/pulls/<N>/reviews` gives the reviewer's latest
review and its `commit_id`; compare it with the PR's head (`gh pr view <N> --json headRefOid`).
The same commit means nothing was pushed since the review: say so and move on only if the user
confirms, for example when every point was answered in its thread rather than in code.

### 4. Hand it back

1. Comment on the ticket: the commits since the reviewed one (`git log --oneline` or
   `gh api .../compare/<reviewed>...<head>`), one line each.
2. Transition to **Ready for Re-Review**.
3. Re-read the changelog until it shows the "Automation for Jira" assignee change. If the
   assignee is not the reviewer from step 2, set it to them with `editJiraIssue`; the rule
   assigns Calvin whoever reviewed.

### 5. Report

Per PR: ticket key, new status, assignee, and the commit count handed over.
