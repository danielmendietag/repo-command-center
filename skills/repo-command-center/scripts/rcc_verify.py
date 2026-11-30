#!/usr/bin/env python3
"""Run the verify commands stored in rcc-state.json and record what they return.

    rcc_verify.py --state reports/rcc-state.json [--root REPO_ROOT] [--dry-run] [--only ID ...]

A stored command is untrusted input: each one must pass the allowlist in rcc_lib before
it runs. A rejected command is never executed; its item is marked `unchecked` and listed
under `rejected` in the summary so the audit can report it as a finding.

Status is derived from output:  resolved -> done,  not resolved -> open,  done -> open again
is reported as a regression. A command whose exit status says it could not run (the path is
gone, the tool is missing) is never read as an answer: its item becomes `stale`.
Exit code: 0 ok, 2 if anything was rejected.
"""
import argparse
import datetime
import json
import os
import subprocess
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from rcc_lib import check_command, could_not_run, dump_json, is_resolved, load_json, resolve_root


def run(cmd, cwd, timeout):
    """Returns (stdout, returncode, error). error is set only when the command did not finish."""
    try:
        p = subprocess.run(cmd, shell=True, cwd=cwd, capture_output=True, text=True, timeout=timeout,
                           env={'PATH': os.environ.get('PATH', '/usr/bin:/bin'), 'LC_ALL': 'C.UTF-8', 'GIT_OPTIONAL_LOCKS': '0'})
        return p.stdout.strip()[:2000], p.returncode, None
    except subprocess.TimeoutExpired:
        return '', None, f'timed out after {timeout}s'


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('--state', required=True)
    ap.add_argument('--root', '--cwd', dest='cwd', default=None,
                    help='where to run the commands. Nothing stored in the state file is trusted for this. Default: the git '
                         'top level of the current directory when its record (.rcc-record, else reports/) is this state file; '
                         'otherwise the parent of the state file\'s directory')
    ap.add_argument('--dry-run', action='store_true', help='check and run, print the summary, do not write the state file')
    ap.add_argument('--check-only', action='store_true', help='validate the commands against the allowlist without running any')
    ap.add_argument('--only', nargs='*', help='limit to these IDs')
    ap.add_argument('--date', default=datetime.date.today().isoformat())
    ap.add_argument('--timeout', type=int, default=20)
    a = ap.parse_args()
    state = load_json(a.state)
    cwd = resolve_root(a.state, a.cwd)
    summary = {'date': a.date, 'cwd': cwd, 'checked': 0, 'closed': [], 'regressed': [], 'stillOpen': [], 'stillDone': [], 'stale': [], 'rejected': [], 'skipped': []}
    groups = [('findings', state.get('findings', [])), ('structuralGaps', state.get('structuralGaps', [])), ('prompts', state.get('prompts', []))]
    for kind, items in groups:
        for it in items:
            if a.only and it['id'] not in a.only:
                continue
            if it.get('status') == 'obsolete':
                continue
            v = it.get('verify') or {}
            cmd = v.get('cmd')
            if not cmd:
                summary['skipped'].append(it['id'])
                continue
            why = check_command(cmd)
            if why:
                summary['rejected'].append({'id': it['id'], 'cmd': cmd, 'reason': why})
                it['status'] = 'unchecked'
                v['lastChecked'] = a.date
                v['rejected'] = why
                continue
            if a.check_only:
                summary['checked'] += 1
                continue
            out, returncode, err = run(cmd, cwd, a.timeout)
            if err:
                summary['rejected'].append({'id': it['id'], 'cmd': cmd, 'reason': err})
                it['status'] = 'unchecked'
                continue
            summary['checked'] += 1
            broken = could_not_run(cmd, returncode)
            if broken:
                # not an answer: do not close, do not regress, do not touch closedOn
                summary['stale'].append({'id': it['id'], 'cmd': cmd, 'reason': broken})
                it['status'] = 'stale'
                v['lastResult'], v['lastChecked'], v['lastError'] = out, a.date, broken
                continue
            v.pop('lastError', None)
            before = it.get('status', 'open')
            resolved = is_resolved(v.get('expectResolved'), out)
            v.pop('rejected', None)
            v['lastResult'], v['lastChecked'] = out, a.date
            it['status'] = 'done' if resolved else 'open'
            if resolved and before != 'done':
                summary['closed'].append(it['id'])
                it['closedOn'] = a.date
            elif not resolved and before == 'done':
                summary['regressed'].append(it['id'])
                it['regressedOn'] = a.date
            elif resolved:
                summary['stillDone'].append(it['id'])
            else:
                summary['stillOpen'].append(it['id'])
    if not a.dry_run and not a.check_only:
        state['lastVerify'] = {k: summary[k] for k in ('date', 'closed', 'regressed', 'stale', 'rejected')}
        dump_json(a.state, state)
    print(json.dumps(summary, indent=1, ensure_ascii=False))
    return 2 if summary['rejected'] else 0


if __name__ == '__main__':
    sys.exit(main())
