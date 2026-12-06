# ARC review tracking in Jira

Shared reference for the `arc-review` skills.

## Site

`arcdevelopment.atlassian.net`, cloudId `96fd5dbe-32a8-40aa-8b37-a9fc8c63a8bc`, project **ARC**
("ARC Development"). Reached through the Atlassian MCP connector, signed in as the person
running the skill, so `currentUser()` in JQL is that person. GitHub repo
`ReactionMechanismGenerator/ARC`.

## One ticket per PR

- Summary `PR #<N> – <PR title>`, labels `pr-review` and `pr-<N>`. Find a PR's ticket with JQL
  `project = ARC AND labels = "pr-<N>"`.
- The PR URL is the ticket's web link (`listJiraIssueRemoteIssueLinks`).
- **Reporter = the PR author. Assignee = whoever acts next.**

## Statuses

Transition with `listJiraIssueTransitions`, matching the status a transition leads to, not the
transition's name: the transition into **Merged** is named "Done". Match by status id; ids
survive a rename, and JQL accepts them (`status = 10009`).

| Status | Id | Means | Next actor |
|---|---|---|---|
| Awaiting Review | 10003 | filed, not yet reviewed | reviewer |
| In Review | 10004 | the reviewer is drafting | reviewer |
| Changes Request | 10006 | review posted, fixes needed | author |
| Ready for Re-Review | 10007 | the author pushed fixes | reviewer |
| Approved for Main | 10009 | nothing left to fix; the PR's base is `main` | author, who merges |
| Approved for Stack | 10010 | nothing left to fix; the PR's base is another PR's branch | author, once the PRs below it merge |
| Merged | 10005 | PR merged into `main` | nobody |
| Merged into Stack | 10011 | PR merged into another PR's branch | nobody |

The PR's base branch at that moment (`gh pr view <N> --json baseRefName`) decides between Main
and Stack. A stacked PR's base becomes `main` once the PRs below it merge, so an Approved for
Stack ticket later moves to Approved for Main.

**Approved** (10008) is retired: nothing moves a ticket into it.

## Stacks

A GitHub stack is a tree of PRs, each based on the branch of the one below it, the bottom one on
`main`. A stack with at least one ticketed PR has one **Epic**; a PR on `main` with nothing
stacked on it has none.

- Epic: summary `GitHub stack <id> (<author login>)`, with `<id>` the stack number the PR
  descriptions give ("GitHub stack #1123"), else `Stack from #<bottom PR> (<author login>)`.
  Label `pr-stack`, reporter the stack's author, no assignee.
- Every ticketed PR of the stack has the Epic as its **parent**.
- Order is a **Blocks** link: the ticket of the PR a branch is based on blocks the ticket of the
  PR stacked on it, so the stacked one reads "is blocked by". A PR with two PRs stacked on it
  blocks both.
- An Epic stays in **Awaiting Review** while any child is open and moves to **Merged** once every
  child is Merged or Merged into Stack. It is never assigned and never in the review queue.
- Find a PR's Epic through the stack: the parent of any ticketed PR in the same tree.

Current: ARC-37 (GitHub stack 1123, alongd), ARC-38 (GitHub stack 1074, kfir4444).

## Labels

- `pr-review`, `pr-<N>`: on every ticket (see above).
- `merge-conflict`: the PR's branch does not merge cleanly into current `main`. It sits beside
  any status, never replaces it: a conflicted PR keeps its review state. Only the **lowest**
  conflicting PR of a stack carries it, because fixing that branch carries the fix to every
  branch above. `pr-review-queue` sets and clears it; no automation rule is involved.

## Automation (owns every assignee change)

| Rule | Fires on | Does |
|---|---|---|
| PR review: hand back to author | → Changes Request, → Approved for Main, → Approved for Stack | assigns the reporter |
| PR review: hand to reviewer | → Ready for Re-Review | assigns **Calvin** (hard-coded) |
| PR review: notify approval | → Approved for Main | comments mentioning the reporter |

The second rule is the known gap: a PR reviewed by anyone other than Calvin comes back to Calvin
on re-review. The reviewer of a round is the person who moved the ticket to **Changes Request**
(the changelog records them); `pr-ready` corrects the assignee to that person.

An assignee change by "Automation for Jira" in the ticket's changelog
(`listJiraIssueChangelogs`) shows a rule fired.

## People

GitHub login → Jira accountId. A login missing here: resolve it with `lookupJiraAccountId` by
name, confirm the match with the user, use it, and tell the user to add the row to this file in
the `arc-review-tools` repo. Someone with no Jira account needs an invitation from a site admin
(Calvin) before they can be reporter or assignee.

| GitHub | Jira accountId | Jira display name |
|---|---|---|
| calvinp0 | `70121:2d028a85-7fc2-41c6-b5fa-61e56ed8e935` | Calvin Pieters |
| alongd | `712020:abaa2477-eae0-4291-977d-4c6567c894b1` | Alon Grinberg Dana |
| kfir4444 | `712020:ca6978bc-14eb-4781-834c-fa7ccf081609` | Kfir Kaplan |
| LeenFahoum | `712020:4979dee8-5c25-4211-bf9d-0ba42c58b75e` | Leen Fahoum |

## MCP gotchas

- Parent: `createJiraIssue` takes `parent: "<Epic key>"`; `editJiraIssue` takes
  `fields: {"parent": {"key": "<Epic key>"}}`. Neither response shows the parent; confirm with
  JQL `parent = <Epic key>`.
- Links: `executeWrite` `createJiraIssueLink` with `{"linkType": "Blocks", "inwardIssue":
  "<base PR's ticket>", "outwardIssue": "<stacked PR's ticket>"}`. Read existing ones from the
  `issuelinks` field; a link added twice is two links, so read first. Removing one is a
  destructive operation: `discover` "delete jira issue link".

- `createJiraIssue` `additional_fields` takes the reporter as a **bare accountId string**,
  `{"reporter": "<accountId>"}`. A `{"id": ...}` object arrives double-wrapped and Jira answers
  "The reporter specified is not a user."
- `editJiraIssue` is the opposite: `fields` takes `{"reporter": {"accountId": "<accountId>"}}`. A bare
  string is rejected with "Reporter is required."
- A web link added twice becomes two links, and nothing removes one. List before adding.
- Statuses, rules, users and ticket deletion are UI-only; the MCP cannot change them.
