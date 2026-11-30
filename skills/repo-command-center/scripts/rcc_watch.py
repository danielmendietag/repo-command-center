#!/usr/bin/env python3
"""Watch run: re-check the record cheaply and say what changed.

    rcc_watch.py --state reports/rcc-state.json [--root REPO_ROOT] [--date YYYY-MM-DD] [--kind watch|audit]

Runs every stored verify command (through the allowlist), lists the files that changed
since the last recorded commit, increments runsOpen on what is still open, and appends a
run entry. Scores that are judgments (readiness, OWASP) are carried forward and marked
`carried`; only counts derived from statuses are recomputed. Prints a JSON summary whose
`changedFiles` is the reading list for the model's judgment pass.

--kind audit is for a delta audit, which re-judges the scores: the appended run entry has
kind "audit", nothing carried, and readiness, owasp, owaspEdition and coverage set to null
for the audit to fill in. rcc_check.py fails while they are null.
"""
import argparse
import datetime
import json
import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from rcc_lib import dump_json, load_json


def git(root, *args):
    p = subprocess.run(['git', '-C', root, *args], capture_output=True, text=True)
    return p.stdout.strip() if p.returncode == 0 else None


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('--state', required=True)
    ap.add_argument('--root', default=None)
    ap.add_argument('--date', default=datetime.date.today().isoformat())
    ap.add_argument('--skill-version', default=None)
    ap.add_argument('--kind', choices=['watch', 'audit'], default='watch')
    a = ap.parse_args()
    root = os.path.abspath(a.root or os.path.join(os.path.dirname(os.path.abspath(a.state)), '..'))
    v = subprocess.run([sys.executable, os.path.join(HERE, 'rcc_verify.py'), '--state', a.state, '--cwd', root, '--date', a.date],
                       capture_output=True, text=True)
    if v.returncode not in (0, 2):
        print(v.stderr, file=sys.stderr)
        return 1
    summary = json.loads(v.stdout)
    st = load_json(a.state)
    prev = st['runs'][-1] if st.get('runs') else {}
    head = git(root, 'rev-parse', '--short', 'HEAD')
    changed, commits = [], None
    if head and prev.get('commit'):
        diff = git(root, 'diff', '--name-only', f'{prev["commit"]}..HEAD')
        if diff is None:
            summary['note'] = f'recorded commit {prev["commit"]} is not in this repository; changed files unknown'
        else:
            changed = [f for f in diff.split('\n') if f]
            commits = len((git(root, 'log', '--oneline', f'{prev["commit"]}..HEAD') or '').split('\n')) if changed else 0
    elif not head:
        summary['note'] = 'not a git repository: changed files unknown, verify results only'
    else:
        summary['note'] = 'no commit recorded on the previous run: changed files unknown'
    items = st.get('findings', []) + st.get('structuralGaps', [])
    for it in items + st.get('prompts', []):
        if it.get('status', 'open') == 'open' and it['id'] not in summary['closed']:
            it['runsOpen'] = it.get('runsOpen', 1) + 1
    open_f = [f for f in st.get('findings', []) if f.get('status', 'open') == 'open']
    run = dict(prev)
    run.update({'date': a.date, 'commit': head, 'kind': 'watch', 'carried': ['readiness', 'owasp', 'coverage'],
                'violations': len([f for f in open_f if f.get('tab', 'viol') == 'viol']),
                'criticals': len([f for f in items if f.get('status', 'open') == 'open' and f.get('severity') == 'critical'])})
    if a.kind == 'audit':
        run.pop('carried')
        run.update({'kind': 'audit', 'readiness': None, 'owasp': None, 'owaspEdition': None, 'coverage': None})
    run.pop('baseline', None)
    run.pop('outputBytes', None)
    if a.skill_version:
        run['skillVersion'] = a.skill_version
    st.setdefault('runs', []).append(run)
    dump_json(a.state, st)
    summary.update({'commit': head, 'previousCommit': prev.get('commit'), 'commits': commits, 'changedFiles': changed,
                    'escalate': [i['id'] for i in items if i.get('status') == 'open' and i.get('runsOpen', 1) >= 3]})
    print(json.dumps(summary, indent=1, ensure_ascii=False))
    return 2 if summary['rejected'] else 0


if __name__ == '__main__':
    sys.exit(main())
