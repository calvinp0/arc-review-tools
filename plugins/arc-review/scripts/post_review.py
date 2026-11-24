#!/usr/bin/env python3
"""Post a review draft to its PR as one GitHub review.

Usage: post_review.py <draft.md> [--dry-run] [--approve]

Runs ``verify_anchors`` first and posts nothing unless every inline point anchors to an added line
and the PR head still matches the draft. The review is pinned to the live head SHA. The verdict in
the draft's first line picks the event: ``changes`` → REQUEST_CHANGES, ``comment`` → COMMENT,
``approve`` → APPROVE. An ``approve`` draft is refused without ``--approve``, which is passed only
after the reviewer has said yes to approving. Text under ``## Body`` goes into the review body,
for points outside the diff. ``--dry-run`` prints the payload and posts nothing.

Prints the review id, state and URL, and the number of inline comments GitHub stored.
"""

import json
import os
import subprocess
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from verify_anchors import REPO, check  # noqa: E402

EVENTS = {'changes': 'REQUEST_CHANGES', 'comment': 'COMMENT', 'approve': 'APPROVE'}


def main(argv):
    flags = {a for a in argv if a.startswith('--')}
    args = [a for a in argv if not a.startswith('--')]
    if len(args) != 1 or flags - {'--dry-run', '--approve'}:
        sys.exit(__doc__)
    (pr, live, verdict, points, body), passed = check(args[0])
    if not passed:
        sys.exit('Not posted: fix the anchors or re-review at the new head.')
    if verdict not in EVENTS:
        sys.exit(f'Not posted: unknown verdict "{verdict}" (expected one of {", ".join(EVENTS)}).')
    if verdict == 'approve' and '--approve' not in flags:
        sys.exit('Not posted: an approve verdict needs the reviewer\'s yes, then --approve.')
    if verdict != 'approve' and not points and not body:
        sys.exit(f'Not posted: a "{verdict}" verdict with no points.')
    summary = f'Review at {live[:9]}.' + (' Points are inline.' if points else '')
    payload = {
        'commit_id': live,
        'event': EVENTS[verdict],
        'body': f'{summary}\n\n{body}' if body else summary,
        'comments': [{'path': p['path'], 'line': p['line'], 'side': 'RIGHT', 'body': p['body']} for p in points],
    }
    if '--dry-run' in flags:
        print(json.dumps(payload, indent=2))
        return
    out = subprocess.run(['gh', 'api', '-X', 'POST', f'repos/{REPO}/pulls/{pr}/reviews', '--input', '-'],
                         input=json.dumps(payload), capture_output=True, text=True)
    if out.returncode != 0:
        sys.exit(f'GitHub refused the review:\n{out.stderr or out.stdout}')
    review = json.loads(out.stdout)
    stored = subprocess.run(['gh', 'api', f'repos/{REPO}/pulls/{pr}/reviews/{review["id"]}/comments',
                             '--paginate', '-q', 'length'], capture_output=True, text=True).stdout.split()
    count = sum(int(n) for n in stored) if stored else 'unknown'
    print(f'review {review["id"]} {review["state"]} {review["html_url"]}')
    print(f'inline comments stored: {count} of {len(points)}')


if __name__ == '__main__':
    main(sys.argv[1:])
