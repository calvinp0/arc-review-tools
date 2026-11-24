#!/usr/bin/env python3
"""Check that every inline point of a review draft anchors to a line the PR adds.

Usage: verify_anchors.py <draft.md>

The draft's first line names the PR (``PR #<N>``) and the head (``head <sha>``). Each inline point
under ``## Inline`` starts with ``- <path>:<line>``. A point is postable as an inline comment only
when ``<line>`` is a ``+`` line of ``gh pr diff <N>`` in ``<path>``. Prints OK or MISS per point and
exits 1 when any point misses or the PR head has moved past the draft's head.
"""

import re
import subprocess
import sys

REPO = 'ReactionMechanismGenerator/ARC'
POINT = re.compile(r'^- (\S+):(\d+)[ \t]*\n((?:  .*\n?|[ \t]*\n)*)', re.M)


def read_draft(path):
    """Return the draft's PR number, head SHA, verdict, inline points and body text."""
    text = open(path).read()
    header = text.splitlines()[0]
    pr = re.search(r'PR #(\d+)', header)
    head = re.search(r'head (\w+)', header)
    verdict = re.search(r'verdict: (\w+)', header)
    if not (pr and head and verdict):
        sys.exit(f'{path}: the first line must name "PR #<N>", "head <sha>" and "verdict: <verdict>"')
    if '## Inline' not in text:
        sys.exit(f'{path}: no "## Inline" section')
    after = text.split('## Inline', 1)[1]
    inline, _, body = after.partition('\n## Body')
    points = []
    for m in POINT.finditer(inline):
        lines = [line[2:] if line.startswith('  ') else line for line in m.group(3).rstrip().splitlines()]
        points.append({'path': m.group(1), 'line': int(m.group(2)), 'body': '\n'.join(lines).strip()})
    body = body.split('\n', 1)[1].strip() if '\n' in body else ''
    return int(pr.group(1)), head.group(1), verdict.group(1).lower(), points, body


def live_head(pr):
    """Return the PR's current head SHA."""
    return subprocess.run(['gh', 'pr', 'view', str(pr), '-R', REPO, '--json', 'headRefOid', '-q', '.headRefOid'],
                          capture_output=True, text=True, check=True).stdout.strip()


def added_lines(pr):
    """Return {path: set of line numbers the PR adds}, read from ``gh pr diff``."""
    diff = subprocess.run(['gh', 'pr', 'diff', str(pr), '-R', REPO],
                          capture_output=True, text=True, check=True).stdout
    added, path, n = {}, None, 0
    for line in diff.splitlines():
        if line.startswith('diff --git'):
            path = None
        elif line.startswith('+++ '):
            path = line[6:] if line.startswith('+++ b/') else None
            if path is not None:
                added.setdefault(path, set())
        elif line.startswith('@@'):
            n = int(re.search(r'\+(\d+)', line).group(1))
        elif path is not None:
            if line.startswith('+'):
                added[path].add(n)
                n += 1
            elif not line.startswith('-') and not line.startswith('\\'):
                n += 1
    return added


def check(draft):
    """Print OK or MISS per point; return the parsed draft, the live head and whether all passed."""
    pr, head, verdict, points, body = read_draft(draft)
    live = live_head(pr)
    ok = live.startswith(head)
    if not ok:
        print(f'HEAD MOVED: draft is at {head}, PR #{pr} is now at {live[:9]}')
    added = added_lines(pr)
    for p in points:
        hit = p['line'] in added.get(p['path'], ())
        ok = ok and hit
        print(f"{'OK  ' if hit else 'MISS'} {p['path']}:{p['line']}")
    print(f'{len(points)} inline point(s), verdict {verdict}')
    return (pr, live, verdict, points, body), ok


if __name__ == '__main__':
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    _, passed = check(sys.argv[1])
    sys.exit(0 if passed else 1)
