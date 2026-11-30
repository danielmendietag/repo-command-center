#!/usr/bin/env python3
"""Fix loop gates: an agent does the work, the finding's verify command decides.

    rcc_fix.py prepare P-NN --state reports/rcc-state.json [--root REPO]
    rcc_fix.py finish  P-NN --state reports/rcc-state.json [--root REPO]
    rcc_fix.py abandon P-NN [--root REPO]

prepare  refuses unless: the target is a git repo with no uncommitted tracked changes, the
         prompt is open, what it depends on is done, its verify command passes the
         allowlist, and the finding currently reproduces. Then it creates a worktree on a
         new branch and writes the prompt (briefing + body) next to it.
finish   runs the same verify command inside the worktree. Resolved -> one commit on the
         branch citing the IDs. Not resolved -> prints the output and leaves everything.
abandon  removes the worktree and deletes the branch (only on an explicit call).

Nothing here pushes, merges, or opens a pull request.
"""
import argparse
import datetime
import json
import os
import re
import subprocess
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from rcc_lib import check_command, could_not_run, dump_json, is_resolved, load_json, resolve_root
from rcc_verify import run


def sh(args, cwd, check=False):
    p = subprocess.run(args, cwd=cwd, capture_output=True, text=True)
    if check and p.returncode != 0:
        raise SystemExit(f'failed: {" ".join(args)}\n{p.stderr.strip()}')
    return p.returncode, p.stdout.strip(), p.stderr.strip()


def verify(cmd, cwd):
    """Returns (stdout, problem). problem is set when the command timed out or could not run;
    its output is then not an answer and must not accept or refuse anything on its own."""
    out, returncode, err = run(cmd, cwd, 30)
    return out, err or could_not_run(cmd, returncode)


def refuse(msg):
    print(json.dumps({'ok': False, 'refused': msg}, indent=1))
    return 3


def paths(root, pid):
    top = sh(['git', 'rev-parse', '--show-toplevel'], root)[1]
    base = top.rstrip('/') + '.rcc-worktrees'
    return top, os.path.join(base, pid), os.path.join(base, f'{pid}.prompt.md')


def title(p):
    t = p.get('title', '')
    return t.get('en', '') if isinstance(t, dict) else t


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('action', choices=['prepare', 'finish', 'abandon'])
    ap.add_argument('prompt_id')
    ap.add_argument('--state')
    ap.add_argument('--root', default=None, help='default: the repository whose record is --state, else the current directory')
    ap.add_argument('--date', default=datetime.date.today().isoformat())
    a = ap.parse_args()
    if not re.fullmatch(r'P-\d{2,4}', a.prompt_id):
        return refuse('prompt id must look like P-07')
    root = resolve_root(a.state, a.root, default='.') if a.state else os.path.abspath(a.root or '.')
    if sh(['git', 'rev-parse', '--is-inside-work-tree'], root)[1] != 'true':
        return refuse('the target is not a git repository; the fix loop needs branches and worktrees')
    top, wt, pfile = paths(root, a.prompt_id)
    if a.action == 'abandon':
        code, _, err = sh(['git', 'worktree', 'remove', '--force', wt], top)
        branches = sh(['git', 'branch', '--list', f'rcc/{a.prompt_id}-*', '--format=%(refname:short)'], top)[1].split()
        for b in branches:
            sh(['git', 'branch', '-D', b], top)
        if os.path.exists(pfile):
            os.remove(pfile)
        print(json.dumps({'ok': code == 0, 'removed': wt, 'deletedBranches': branches, 'error': err or None}, indent=1))
        return 0 if code == 0 else 1
    if not a.state:
        return refuse('--state is required')
    st = load_json(a.state)
    by = {p['id']: p for p in st.get('prompts', [])}
    p = by.get(a.prompt_id)
    if not p:
        return refuse(f'{a.prompt_id} is not in the state file')
    v = p.get('verify') or {}
    why = check_command(v.get('cmd', ''))
    if why:
        return refuse(f'verify command is outside the allowlist ({why}); it will not be run and cannot be an acceptance test')
    if a.action == 'prepare':
        if p.get('status', 'open') != 'open':
            return refuse(f'{a.prompt_id} is {p.get("status")}, not open')
        blocked = [d for d in p.get('dependsOn', []) if by.get(d, {}).get('status', 'open') != 'done']
        if blocked:
            return refuse(f'depends on prompts that are not done: {", ".join(blocked)}')
        if sh(['git', 'status', '--porcelain', '--untracked-files=no'], top)[1]:
            return refuse('the working tree has uncommitted changes to tracked files; commit or stash them first')
        if os.path.exists(wt):
            return refuse(f'a worktree for {a.prompt_id} already exists at {wt}; finish or abandon it first')
        before, problem = verify(v['cmd'], top)
        if problem:
            return refuse(f'the verify command could not run ({problem}); it cannot be an acceptance test until the record is corrected')
        if is_resolved(v.get('expectResolved'), before):
            return refuse(f'the finding no longer reproduces (verify returned {before!r}); run a watch instead of a fix')
        slug = re.sub(r'[^a-z0-9]+', '-', title(p).lower()).strip('-')[:40].strip('-')
        branch = f'rcc/{a.prompt_id}-{slug}'
        os.makedirs(os.path.dirname(wt), exist_ok=True)
        sh(['git', 'worktree', 'add', '-q', wt, '-b', branch], top, check=True)
        with open(pfile, 'w', encoding='utf-8') as f:
            f.write(f'# {a.prompt_id} · {title(p)}\n\nWork ONLY inside: {wt}\nBranch: {branch}\n'
                    f'Acceptance test (run from the worktree root): {v["cmd"]}\nPasses when the output is: {v.get("expectResolved")}\n\n'
                    f'## Repo briefing\n\n{st.get("briefing", "").rstrip()}\n\n## Prompt\n\n{p.get("body", "").rstrip()}\n')
        print(json.dumps({'ok': True, 'root': top, 'worktree': wt, 'branch': branch, 'promptFile': pfile, 'verify': v['cmd'],
                          'expectResolved': v.get('expectResolved'), 'before': before, 'closes': p.get('findings', [])}, indent=1))
        return 0
    # finish
    if not os.path.isdir(wt):
        return refuse(f'no worktree at {wt}; run prepare first')
    after, problem = verify(v['cmd'], wt)
    if problem or not is_resolved(v.get('expectResolved'), after):
        print(json.dumps({'ok': False, 'accepted': False, 'verify': v['cmd'], 'expected': v.get('expectResolved'), 'got': after, 'problem': problem,
                          'worktree': wt, 'next': 'keep working in the worktree, or abandon it'}, indent=1))
        return 1
    rel = os.path.relpath(os.path.abspath(a.state), top)
    wstate = os.path.join(wt, rel)
    tracked = not rel.startswith('..') and sh(['git', 'ls-files', '--error-unmatch', rel], wt)[0] == 0
    if tracked:
        ws = load_json(wstate)
        for it in ws.get('prompts', []) + ws.get('findings', []) + ws.get('structuralGaps', []):
            if it['id'] != a.prompt_id and it['id'] not in p.get('findings', []):
                continue
            iv = it.get('verify') or {}
            if not iv.get('cmd') or check_command(iv['cmd']):
                continue          # each item is closed by its own command, never by association
            got, bad = verify(iv['cmd'], wt)
            if not bad and is_resolved(iv.get('expectResolved'), got):
                it['status'], it['closedOn'] = 'done', a.date
                iv['lastResult'], iv['lastChecked'] = got, a.date
        dump_json(wstate, ws)
    sh(['git', 'add', '-A'], wt, check=True)
    if not sh(['git', 'status', '--porcelain'], wt)[1]:
        return refuse('verify passes but the worktree has no changes to commit')
    msg = (f'{a.prompt_id}: {title(p)}\n\nCloses {", ".join(p.get("findings", []))}.\n'
           f'Acceptance: `{v["cmd"]}` returned {after!r} (expected {v.get("expectResolved")!r}).\n')
    sh(['git', 'commit', '-q', '-m', msg], wt, check=True)
    commit = sh(['git', 'rev-parse', '--short', 'HEAD'], wt)[1]
    branch = sh(['git', 'rev-parse', '--abbrev-ref', 'HEAD'], wt)[1]
    files = sh(['git', 'show', '--stat', '--format=', 'HEAD'], wt)[1]
    print(json.dumps({'ok': True, 'accepted': True, 'branch': branch, 'commit': commit, 'worktree': wt, 'got': after, 'stateUpdatedOnBranch': tracked,
                      'files': files.split('\n'), 'next': f'review with: git diff {sh(["git", "rev-parse", "--abbrev-ref", "HEAD"], top)[1]}...{branch}  — merging is your decision'}, indent=1))
    return 0


if __name__ == '__main__':
    sys.exit(main())
