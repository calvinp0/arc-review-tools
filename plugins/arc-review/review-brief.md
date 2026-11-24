# Review brief: ARC PR #{PR} (round {ROUND})

PR: https://github.com/ReactionMechanismGenerator/ARC/pull/{PR}, "{TITLE}", author {AUTHOR}.
Head: {HEAD_SHA}. Base: {BASE_BRANCH}, merge-base {MERGE_BASE}.
Worktree, checked out at the head with ARC's Cython extensions built: {WORKTREE}
The PR's own diff: `git -C {WORKTREE} diff {MERGE_BASE} HEAD`.
The PR body: `gh pr view {PR} -R ReactionMechanismGenerator/ARC --json body -q .body`.

## What the PR does

{SUMMARY}

## Earlier points

{EARLIER_POINTS}

Judge each earlier point against the code at the head, never against the author's reply. Report
a point only if it still fails at the head, and mark it **still open**. A point that is now fixed
stays out of your file.

## Your output

Write your findings to the file named in your task, one section per finding:

    ### <short title>
    - path:line — an exact line in the HEAD version of the file. Prefer a line the PR added or
      changed (a `+` line of the diff above). If the right line is outside the diff, say so.
    - Kind: still open, needs fixing, or new bug.
    - Problem: what goes wrong, and the concrete input or scenario that triggers it.
    - Evidence: the call path, plus any command or script you ran and its output.

Only those three kinds are findings. Your file holds the problem and its trigger, never a fix:
the author chooses the fix. Something that checks out gets one line under a closing "Checked"
heading, not a finding. If nothing survives, write "No findings" and list what you checked.

## Rules

- Read-only on the repository. Make no commits or pushes, and do not run `git stash` (it is
  shared across worktrees) or check out another ref. Do not comment on GitHub or touch Jira. If
  you edit a file to mutation-test, restore it before you finish and confirm `git status` is
  clean.
- Write scratch scripts only under {SCRATCH_DIR}.
- Run only the test files the PR touches or impacts, one pytest process at a time. Never run the
  whole `arc/` suite.
- Follow ARC's `CLAUDE.md` (in the worktree): its house rules apply to every added line.
- The reviewer's own rules: read `~/.claude/pr-review-style.md`. Its point rules govern what you
  report, and its "Reviewer rules" section, if present, governs how you run things.
