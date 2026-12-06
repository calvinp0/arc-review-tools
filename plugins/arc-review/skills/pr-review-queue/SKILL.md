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

### 1. Sweep approved tickets

JQL `project = ARC AND status in (10009, 10010)` (Approved for Main, Approved for Stack). For
each, resolve the PR (step 3) and run
`gh pr view <N> -R ReactionMechanismGenerator/ARC --json state,baseRefName,mergedAt,mergedBy`.

- `MERGED` into `main` → transition to **Merged** and comment `Merged into main <date> by <login>.`
- `MERGED` into any other base → transition to **Merged into Stack** and comment
  `Merged into <base> <date> by <login>.`
- `OPEN` in Approved for Stack with base now `main` → transition to **Approved for Main**.
- `OPEN` in Approved for Main with a base other than `main` → transition to **Approved for Stack**.
- `CLOSED` unmerged, or `OPEN` with a status that matches its base → leave it; list it in the report.

Every open ticket in **Approved for Main** after these moves: check GitHub still holds the
approval (`gh pr view <N> --json reviewDecision`). `main`'s branch rule dismisses an approval
whenever the PR's merge-base changes, which happens each time a PR below it in a stack merges,
with no new code pushed. On `REVIEW_REQUIRED`, find the dismissed approval and its reviewer in
`gh api .../pulls/<N>/reviews`, list the commits since its `commit_id`, and check every merge
among them with `git show --remerge-diff <sha>`. Only merges whose resolutions stay inside the
conflict: the approval is re-posted on the original reviewer's yes (step 5), or, when that
reviewer is someone else, listed in the report for them. Anything else goes to the reviewer as in
step 1b's "Cleared" case.

Done when every approved ticket is merged, moved, or listed.

### 1a. Sync stacks

Rebuild every stack from GitHub (`gh pr list --state open ... --json
number,headRefName,baseRefName`, as in `pr-ticket` step 4a) and bring Jira in line with it
(`jira.md`, "Stacks"):

- A tree with a ticketed PR and no Epic gets one.
- Each ticketed PR has its tree's Epic as parent; fix any that differs.
- Each ticketed PR is blocked by the ticket of the PR its branch is based on now. A link from an
  open ticket that the PR is no longer based on is removed; a link from a Merged or Merged into
  Stack ticket stays as history.
- An Epic whose children are all Merged or Merged into Stack moves to **Merged**.

Done when every open ticketed PR's parent and blocking link match GitHub.

### 1b. Sweep merge conflicts

GitHub's `mergeable` compares a stacked PR only with its immediate base, so it misses a stack
that no longer merges into `main`. Test against `main` instead, without a checkout:

```
git fetch origin main <branch>
git merge-tree --write-tree --name-only origin/main origin/<branch>
```

Exit status 1 is a conflict; the lines after the tree id name the files. Run it for every ticket
in a status other than Merged and Merged into Stack.

**Conflicted.** Group the tickets by Epic; the lowest conflicting PR, following the Blocks
links, is the one to fix. Find the
`main` merge that caused it by re-running `merge-tree` against each first-parent commit of
`main` since the branch's merge-base: the first that conflicts is the cause. On that ticket:

- Add the `merge-conflict` label (`editJiraIssue`, sending the full label list).
- Comment once: `Conflicts with main since <sha> (#<PR>): <file> (<n> hunks), …`, and for a
  stack, the PRs above it that it blocks.

The PRs above it get no label and no comment. A ticket already labelled gets no second comment.

**Cleared.** A labelled ticket whose branch now merges cleanly: the author has resolved it.

1. List the commits since the last reviewed head (`commit_id` of this reviewer's latest review).
2. Each merge commit among them: `git show --remerge-diff <sha>` shows how the author resolved
   it. A rebase: `git range-diff <old-base>..<reviewed-head> <new-base>..<head>`.
3. Only merges or rebases onto `main`, and a resolution that keeps both sides' intent within the
   conflicting hunks: remove the label, comment `Conflict resolved in <sha>; resolution
   checked.`, keep the status. Check the reviewer's approval still stands on GitHub
   (`gh api .../pulls/<N>/reviews`); a dismissed approval is re-posted only on the reviewer's yes
   (step 5).
4. Anything else (new non-merge commits, or a resolution that changes logic outside the
   conflict): remove the label and show the reviewer the diff; on their word the ticket goes to
   **Ready for Re-Review** and joins the queue in step 2.

Done when every open ticket's branch is tested and every label matches the result.

### 2. Build the queue

```
project = ARC AND issuetype != Epic
AND status in ("Awaiting Review", "Ready for Re-Review", "In Review")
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

Every review runs as subagents, in parallel, each writing its findings to its own file in the
session scratchpad. Brief them through one shared file: copy `../../review-brief.md` (relative
to this skill's base directory) into the scratchpad as `BRIEF-<N>.md` and fill every `{...}`
placeholder: the PR, head, base and merge-base, worktree, scratch directory, a short summary of
what the PR does, and the earlier points of a re-review round (or "None, round 1"; on round 1,
list any bot or human threads the author says are fixed, so they are re-checked rather than
repeated). Each subagent's prompt names the brief, its output file and its role's scope below;
the brief carries everything the roles share.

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
and keep only points that survive the style file. Re-run any reviewer evidence a point rests on
before keeping it.

Each draft goes to the session scratchpad as `draft-<N>.md`, in the shape the posting script
reads:

```
# PR #<N> (<ticket key>) head <short sha> — verdict: <changes|comment|approve>

<chemistry reviewer used or not, and why>

## Inline

- <path>:<line>
  <comment body, every line indented two spaces>

## Body

<points whose line is outside the diff, each with its path:line; omit the section if none>
```

Then check it: `python3 ../../scripts/verify_anchors.py <draft>` prints OK or MISS per point and
fails if the PR head has moved. Move a MISS to an added line that shows the problem, or into
`## Body`. Every point passes before the draft is presented.

The verdict is decided by the points:

| Verdict | When | GitHub event | Jira status |
|---|---|---|---|
| **changes** | at least one point must be fixed before merging | `REQUEST_CHANGES` | Changes Request |
| **comment** | points remain, none blocks merging (questions, things to confirm) | `COMMENT` | Changes Request |
| **approve** | no point survives | `APPROVE` | Approved for Main when the PR's base is `main`, otherwise Approved for Stack |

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

1. Post one review: `python3 ../../scripts/post_review.py <draft>` (relative to this skill's
   base directory). It re-checks the anchors and the head, posts nothing if either fails, takes
   the event from the draft's verdict, and reports how many inline comments GitHub stored. An
   approve draft also needs `--approve`, passed only after the reviewer's yes. `--dry-run`
   prints the payload without posting. A submitted review's event cannot be changed afterwards.
2. Comment on the ticket: the review URL, then one line per open point.
3. Transition to the verdict's Jira status.
4. Re-read the changelog: an assignee change by "Automation for Jira" to the **PR author**
   confirms the handback. Any other assignee means the reporter is wrong: fix the reporter and
   the assignee. No automation change at all means the rule does not fire on that status: set
   the assignee to the PR author with `editJiraIssue` and tell the user which rule to fix.

Done when every cleared ticket is posted, commented, transitioned and handed back. Then remove
the review worktree and the ticket's brief, findings and draft files from the scratchpad.

### 7. Report

Per ticket: key, PR, new status, new assignee, review URL. Then the leftovers: Approved for
Main or for Stack but unmerged, closed unmerged, unresolved, deferred. Then the conflicts: each
labelled ticket, the `main` commit that caused it, and the PRs it blocks.
