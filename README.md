# arc-review-tools

Claude Code skills that track ARC pull-request reviews in Jira, so everyone can see which PRs
wait for review, which wait for fixes, and which are approved.

## How it works

Each PR gets one ticket in the Jira project **ARC** on `arcdevelopment.atlassian.net`. The
ticket's assignee is always **whoever acts next**, and Jira automation moves it for you.

```
author: /arc-review:pr-ticket 1093       → Awaiting Review, assigned to the reviewer
reviewer: /arc-review:pr-review-queue    → drafts the review; on "post", posts it on GitHub
                                           → Changes Request, assigned back to the author
author: pushes fixes, /arc-review:pr-ready 1093
                                         → Ready for Re-Review, assigned to the reviewer
reviewer: /arc-review:pr-review-queue    → re-review … until Approved for Main
                                           (Approved for Stack while the base is another PR)
author or reviewer merges                → next queue run moves the ticket to Merged
                                           (Merged into Stack when the base is another PR)
```

A stacked PR's ticket sits under one Epic per GitHub stack, and each ticket "is blocked by" the
ticket of the PR its branch is based on. `pr-ticket` places new tickets; every queue run re-syncs
the Epics and links with GitHub.

A PR whose branch no longer merges into `main` gets the `merge-conflict` label (on the lowest
PR of a stack only) and a comment naming the `main` commit it conflicts with. The status is
unchanged. Once the author resolves it, the next queue run checks the resolution and removes the
label; only a resolution that changes more than the conflict goes back for re-review.

Nothing is ever posted to GitHub without the reviewer saying so.

## Setup (once)

1. **Jira account.** Accept the invitation to `arcdevelopment.atlassian.net`. Ask Calvin for one
   if you have none.
2. **Atlassian connector.** On claude.ai: Settings → Connectors → Atlassian, and sign in to
   `arcdevelopment`. Claude Code picks the connector up from your claude.ai account. Everything
   the skills do in Jira is done as you.
3. **GitHub CLI.** `gh auth status` must show you signed in; reviews are posted as you.
4. **Install the plugin** in Claude Code:
   ```
   /plugin marketplace add calvinp0/arc-review-tools
   /plugin install arc-review@arc-review-tools
   ```
   Update later with `/plugin marketplace update arc-review-tools` and
   `/plugin update arc-review@arc-review-tools`, then restart Claude Code.
5. **Slack notifications.** In Slack open **Apps → Jira Cloud → Home**, sign in with your
   Atlassian account, and keep personal notifications on. Every handoff assigns the ticket to
   whoever acts next, so you get a DM when a PR is ready for your review and when your PR's
   review is done.
6. **Add yourself to the people table** in `plugins/arc-review/jira.md` (GitHub login → Jira
   accountId) with a PR here. Until then the skills look you up by name and ask you to confirm.

## Your review style (reviewers)

`pr-review-queue` drafts reviews in **your** style, read from `~/.claude/pr-review-style.md`.
Without that file it uses plain defaults and says so. Write your own; a starting point:

```markdown
# My PR review style

- What a draft contains: e.g. only problems, or also questions and suggestions.
- How each point is anchored: e.g. an exact path:line at the PR head.
- Whether to propose fixes or code suggestions.
- Tone and words to avoid.
- What must be proven before it is written down (a failing test, a traced call path).

## Reviewer rules

- How the reviewer subagents run things on your machine: e.g. your exact pytest command, a
  memory cap, a lock file, an env var.
```

The reviewer subagents read this file too: its points rules decide what they report, and a
`## Reviewer rules` section, if present, tells them how to run tests and scripts.

## What a review run uses

- `plugins/arc-review/review-brief.md`: the shared brief every reviewer subagent gets, filled
  in per PR.
- `plugins/arc-review/scripts/verify_anchors.py <draft>`: checks every inline point sits on a
  line the PR adds, and that the PR head has not moved.
- `plugins/arc-review/scripts/post_review.py <draft> [--dry-run] [--approve]`: re-runs that check
  and posts the draft as one review at the head. It needs only `python3` and `gh`.

## Known gap

The Jira rule that hands a re-review to the reviewer always assigns **Calvin**. When someone
else reviews, `/arc-review:pr-ready` puts the ticket back on the right reviewer; moving the
ticket to Ready for Re-Review by hand in Jira does not, so reassign it yourself there.
