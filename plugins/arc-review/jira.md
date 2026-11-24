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

Names are exact. Transition by target status name from `listJiraIssueTransitions`.

| Status | Means | Next actor |
|---|---|---|
| Awaiting Review | filed, not yet reviewed | reviewer |
| In Review | the reviewer is drafting | reviewer |
| Changes Request | review posted, fixes needed | author |
| Ready for Re-Review | the author pushed fixes | reviewer |
| Approved | nothing left to fix | author, who merges |
| Done | PR merged | nobody |

## Automation (owns every assignee change)

| Rule | Fires on | Does |
|---|---|---|
| PR review: hand back to author | → Changes Request, → Approved | assigns the reporter |
| PR review: hand to reviewer | → Ready for Re-Review | assigns **Calvin** (hard-coded) |
| PR review: notify approval | → Approved | comments mentioning the reporter |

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

- `createJiraIssue` `additional_fields` takes the reporter as a **bare accountId string**,
  `{"reporter": "<accountId>"}`. A `{"id": ...}` object arrives double-wrapped and Jira answers
  "The reporter specified is not a user."
- `editJiraIssue` is the opposite: `fields` takes `{"reporter": {"accountId": "<accountId>"}}`. A bare
  string is rejected with "Reporter is required."
- A web link added twice becomes two links, and nothing removes one. List before adding.
- Statuses, rules, users and ticket deletion are UI-only; the MCP cannot change them.
