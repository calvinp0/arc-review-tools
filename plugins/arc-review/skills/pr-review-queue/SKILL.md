---
name: pr-review-queue
description: Work the Jira PR-review queue — close merged tickets, draft reviews for tickets waiting on you, and on your word post them to GitHub and hand the ticket back.
disable-model-invocation: true
---

# PR review queue

For the reviewer. Read `../../jira.md` (relative to this skill's base directory) first. The
reviewer is the person running this skill; the rules move the assignee, this skill moves the
status.

## Your review style

Load `~/.claude/pr-review-style.md` before drafting anything. It is the reviewer's own: what
counts as a point, tone, words to avoid, whether to propose fixes. Its rules govern every draft.

When the file is missing, tell the user at the start of the run that their reviews will use
plain defaults until they write one, and point them to the template in the `arc-review-tools`
README. Defaults: each point names a `path:line` at the PR head and says what goes wrong and
when.

## Steps

### 1. Sweep merged tickets

JQL `project = ARC AND status = Approved`. For each, resolve the PR (step 3) and run
`gh pr view <N> -R ReactionMechanismGenerator/ARC --json state,mergedAt,mergedBy`.

- `MERGED` → transition to **Done** and comment `Merged <date> by <login>.`
- `CLOSED` unmerged, or still `OPEN` → leave it; list it in the report.

Done when every Approved ticket is either Done or listed.

### 2. Build the queue

```
project = ARC AND status in ("Awaiting Review", "Ready for Re-Review", "In Review")
AND assignee = currentUser() ORDER BY updated ASC
```

A ticket already **In Review** is a draft an earlier run left unfinished: resume it, keep the
status. Show the queue (key, PR, status, round) before reviewing anything.

### 3. Resolve each ticket's PR

The `github.com/ReactionMechanismGenerator/ARC/pull/<N>` web link, otherwise `#<N>` in the
summary. A ticket with neither is reported as unresolved; ask, never guess a number.

### 4. Draft each review

Check the ticket's reporter against the PR author (`gh pr view <N> --json author`, mapped through
the people table). A ticket filed by someone else on the author's behalf carries the filer as
reporter, and the handback rule would then send the review to the filer. Correct the reporter
with `editJiraIssue` before going on.

Transition the ticket to **In Review**. Review the PR at its head SHA in a git worktree beside
the user's ARC checkout, following ARC's `CLAUDE.md`. For a stacked PR, review the PR's own diff
against its base branch, not against `main`.

A ticket that came from **Ready for Re-Review** is a re-review round. Read this reviewer's
earlier reviews and their threads (`gh api repos/ReactionMechanismGenerator/ARC/pulls/<N>/reviews`
and `.../comments`) and the commits since the last one. Judge each earlier point against the
code at the head, not against the author's reply: resolved (drop it) or still open (carry it).

#### Reviewers

Every review runs as subagents, in parallel, each briefed with the PR, the base, the worktree,
the earlier points of a re-review round, and the style file's rules, and each writing its
findings to a file:

- **Code reviewer, always.** Correctness and edge cases, every earlier point, tests that cannot
  fail (fixtures that never reach the changed code, over-mocking, skips), and ARC's house rules
  in `CLAUDE.md`. It proves each bug: the call path, and where cheap a small script or the one
  relevant test.

  It reads every added line for **commentary**, a needs-fixing point wherever it appears: an
  inline `#` comment in ARC code or tests, and any docstring or comment that discusses, argues
  or justifies (why this design, what was considered, what a reviewer asked, what it replaces)
  instead of describing what the code does. A docstring states behaviour; the reasoning belongs
  in the PR conversation.
- **Chemistry reviewer, when the PR touches chemistry**: species or TS geometry, bond orders,
  charge, spin and multiplicity, electron counts, resonance, reaction families and atom mapping,
  NMD and TS validation, IRC, conformers and rotors, thermo, kinetics, symmetry numbers, levels
  of theory, ESS inputs and output parsing. It checks the chemistry against the literature and
  the group knowledge base (rag-drg `search_knowledge`, `lookup_level_of_theory`), and that each
  result stays physically sensible; a test asserting a physically wrong answer is a finding.

Decide on the chemistry reviewer from the diff itself, file names and changed lines, and state
the decision and its reason at the top of the draft. Pure engineering (scheduling, queues, SSH,
file handling, CI) runs the code reviewer alone.

Merge the reviewers' findings into one draft: drop duplicates, keep each point's `path:line`,
and keep only points that survive the style file.

Each draft goes to the session scratchpad with one verdict, decided by its points:

| Verdict | When | GitHub event | Jira status |
|---|---|---|---|
| **changes** | at least one point must be fixed before merging | `REQUEST_CHANGES` | Changes Request |
| **comment** | points remain, none blocks merging (questions, things to confirm) | `COMMENT` | Changes Request |
| **approve** | no point survives | `APPROVE` | Approved |

Done when every queued ticket has a draft and a verdict, or a stated reason it has none.

### 5. Stop for the reviewer

Present the drafts, one per ticket, each with its verdict. **Wait.** A posted review is
public; only the reviewer's explicit word ("post", "post 1 and 3") sends anything, with the
verdict as drafted unless the reviewer changes it.

An **approve** verdict always gets its own question before anything is posted, even after
"post": name the PR and ticket and ask whether to approve. Approval is posted only on a yes to
that question; on anything else the ticket stays where it is.

A ticket the reviewer defers goes back to the status it came from.

### 6. Post and hand back

For each ticket cleared:

1. Post one review: `gh api repos/ReactionMechanismGenerator/ARC/pulls/<N>/reviews` with
   `commit_id` = head SHA, `event` from the verdict table, and `comments[]` of `{path, line,
   side: "RIGHT", body}`. A point whose line is outside the diff goes in the review `body` with
   its `path:line`. A submitted review's event cannot be changed afterwards.
2. Comment on the ticket: the review URL, then one line per open point.
3. Transition to the verdict's Jira status.
4. Re-read the changelog: an assignee change by "Automation for Jira" to the **PR author**
   confirms the handback. Any other assignee means the reporter is wrong: fix the reporter and
   the assignee.

Done when every cleared ticket is posted, commented, transitioned and handed back.

### 7. Report

Per ticket: key, PR, new status, new assignee, review URL. Then the leftovers: Approved but
unmerged, closed unmerged, unresolved, deferred.
