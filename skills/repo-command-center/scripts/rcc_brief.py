#!/usr/bin/env python3
"""Print the one-screen brief from rcc-state.json. This is the default output of a run.

    rcc_brief.py --state reports/rcc-state.json [--top 5]
"""
import argparse
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from rcc_lib import BAND_HOURS, load_json

ORDER = {'critical': 0, 'high': 1, 'medium': 2, 'low': 3}


def title(i):
    t = i.get('title', '')
    return t.get('en', '') if isinstance(t, dict) else t


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--state', required=True)
    ap.add_argument('--top', type=int, default=5)
    a = ap.parse_args()
    st = load_json(a.state)
    runs = st.get('runs', [])
    run = runs[-1] if runs else {}
    items = st.get('findings', []) + st.get('structuralGaps', [])
    by = lambda s: [i for i in items if i.get('status', 'open') == s]
    op, done, unc, stale = by('open'), by('done'), by('unchecked'), by('stale')
    ow = run.get('owasp') or {}
    print(f"{st.get('repo', '?')} · {run.get('date', '?')} · commit {run.get('commit') or 'none'} · skill {run.get('skillVersion', '?')}")
    line = f"readiness {run['readiness']}%" if run.get('readiness') is not None else 'readiness not yet judged'
    if len(runs) > 1 and isinstance(runs[-2].get('readiness'), (int, float)) and isinstance(run.get('readiness'), (int, float)):
        d = run['readiness'] - runs[-2]['readiness']
        line += f" ({'+' if d >= 0 else ''}{d} since {runs[-2].get('date')})"
    print(line + f" · criticals {run.get('criticals', 'n/a')} · OWASP {run.get('owaspEdition') or '?'}: {ow.get('fail', 0)} fail, {ow.get('risk', 0)} at risk")
    print(f"items: {len(op)} open · {len(done)} done · {len(unc)} unchecked · {len(stale)} stale")
    lv = st.get('lastVerify') or {}
    if lv:
        if lv.get('closed'):
            print('  closed since last check: ' + ', '.join(lv['closed']))
        if lv.get('regressed'):
            print('  REGRESSED: ' + ', '.join(lv['regressed']))
        for r in lv.get('stale', []):
            print(f"  STALE verify for {r['id']}: {r['reason']}")
        for r in lv.get('rejected', []):
            print(f"  REJECTED verify for {r['id']}: {r['reason']}")
    if op:
        print(f'\ntop open (of {len(op)}):')
        for i in sorted(op, key=lambda i: (ORDER.get(i.get('severity'), 9), -i.get('runsOpen', 1), i['id']))[:a.top]:
            age = f", open {i['runsOpen']} runs" if i.get('runsOpen', 1) > 1 else ''
            print(f"  {i['id']:6} {i.get('severity', '?'):8} {title(i)}  → {', '.join(i.get('prompts', [])) or 'no prompt'}{age}")
    ps = [p for p in st.get('prompts', []) if p.get('status', 'open') == 'open']
    blocked = {p['id'] for p in ps}
    ready = [p for p in ps if not (set(p.get('dependsOn', [])) & blocked)]
    if ready:
        print('\nnext, unblocked:')
        for p in sorted(ready, key=lambda p: (ORDER.get(p.get('severity'), 9), BAND_HOURS.get(p.get('effort'), 99), p['id']))[:a.top]:
            print(f"  {p['id']:6} {p.get('effort', '?'):11} {title(p)}")
    hrs = sum(BAND_HOURS.get(p.get('effort'), 0) for p in ps)
    print(f"\nremaining effort: {hrs:g}h across {len(ps)} prompts · full report: rcc_render.py · state: {a.state}")


if __name__ == '__main__':
    main()
