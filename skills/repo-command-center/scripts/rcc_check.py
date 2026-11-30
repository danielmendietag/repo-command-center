#!/usr/bin/env python3
"""Mechanical pre-delivery checks. Exit 0 = clean, 1 = at least one error.

    rcc_check.py --state reports/rcc-state.json [--html REPORT.html] [--content CONTENT.json]

State:   IDs unique and never reused, every finding has a verify command inside the
         allowlist and reaches a prompt, every prompt closes something and has a body.
HTML:    the checks in references/output-formats.md, contrast of both palettes, and the
         traceability matrix in references/tab-depth.md.
Warnings do not fail the run; they are printed for the audit to weigh.
"""
import argparse
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from rcc_lib import BAND_HOURS, check_command, contrast, load_json

TEXT_VARS = ('ink', 'ink2', 'ink3', 'accent', 'ok', 'warn', 'bad', 'na')
SURFACES = ('bg', 'panel', 'panel2')


def check_state(st, errs, warns):
    seen = {}
    for kind in ('findings', 'structuralGaps', 'prompts'):
        for it in st.get(kind, []):
            i = it.get('id')
            if not i:
                errs.append(f'{kind}: item without id')
                continue
            if i in seen:
                errs.append(f'duplicate id {i} ({seen[i]} and {kind})')
            seen[i] = kind
    for r in st.get('retiredIds', []):
        if r in seen:
            errs.append(f'retired id {r} is in use again')
    prompts = {p['id']: p for p in st.get('prompts', []) if p.get('id')}
    for it in st.get('findings', []) + st.get('structuralGaps', []):
        v = it.get('verify') or {}
        if not v.get('cmd'):
            errs.append(f'{it["id"]}: no verify command')
        else:
            why = check_command(v['cmd'])
            if why:
                errs.append(f'{it["id"]}: verify command outside the allowlist — {why}')
        if 'expectResolved' not in v:
            errs.append(f'{it["id"]}: verify has no expectResolved')
        if it.get('status', 'open') == 'open' and not it.get('accepted'):
            if not it.get('prompts'):
                errs.append(f'{it["id"]}: open with no prompt and not marked accepted')
            for p in it.get('prompts', []):
                if p not in prompts:
                    errs.append(f'{it["id"]}: points at unknown prompt {p}')
        if it.get('runsOpen', 1) >= 3 and it.get('status') == 'open':
            warns.append(f'{it["id"]}: open for {it["runsOpen"]} runs — escalate or record as accepted debt')
    for p in prompts.values():
        if not p.get('findings'):
            errs.append(f'{p["id"]}: closes nothing')
        for f in p.get('findings', []):
            if f not in seen:
                errs.append(f'{p["id"]}: closes unknown item {f}')
        for d in p.get('dependsOn', []):
            if d not in prompts:
                errs.append(f'{p["id"]}: depends on unknown prompt {d}')
        if p.get('status', 'open') == 'open' and not (p.get('body') or '').strip():
            errs.append(f'{p["id"]}: no prompt body')
        if p.get('effort') not in BAND_HOURS and not str(p.get('effort', '')).startswith('unknown'):
            warns.append(f'{p["id"]}: effort {p.get("effort")!r} is not a band; it will not be summed')
    # dependency cycles
    def cyc(i, path):
        if i in path:
            return True
        return any(cyc(d, path | {i}) for d in prompts.get(i, {}).get('dependsOn', []) if d in prompts)
    for i in prompts:
        if cyc(i, set()):
            errs.append(f'{i}: dependency cycle')
            break
    if not st.get('runs'):
        errs.append('no runs recorded')
    elif st['runs'][-1].get('kind') == 'audit' and st['runs'][-1].get('readiness') is None:
        errs.append('the last run is an audit with no readiness: fill in the run entry rcc_watch.py --kind audit appended '
                    '(readiness, owasp, owaspEdition, coverage)')
    return seen


def css_vars(block):
    return dict(re.findall(r'--([a-z0-9-]+):\s*(#[0-9a-fA-F]{3,6})', block))


def check_html(doc, st, ids, errs, warns):
    body = doc[doc.index('<div class="app">'):doc.rindex('<script>')] if '<div class="app">' in doc else doc
    found = re.findall(r'\sid="([^"]+)"', body)
    for i in sorted(set(found)):
        if found.count(i) > 1:
            errs.append(f'duplicate id attribute {i} ({found.count(i)}x)')
    panels = set(re.findall(r'<section role="tabpanel" id="([^"]+)"', body))
    rail = set(re.findall(r'data-tab="([^"]+)"', body))
    for x in sorted(panels ^ rail):
        errs.append(f'rail/panel mismatch: {x}')
    for href in sorted(set(re.findall(r'<a class="xref" href="#([^"]+)"', body))):
        tab, _, anchor = href.partition(':')
        if tab not in panels:
            errs.append(f'xref to unknown tab: {href}')
        elif anchor and anchor not in found:
            errs.append(f'xref to missing anchor: {href}')
    for did, shown in re.findall(r'<details class="prompt[^"]*" id="([^"]+)"><summary><span class="prompt-id">([^<]+)', body):
        if did != shown:
            errs.append(f'prompt id mismatch: {did} vs {shown}')
    prose = re.sub(r'<pre>.*?</pre>|<code>.*?</code>|<script.*?</script>', '', body, flags=re.S)
    left = re.findall(r'\{\{[A-Z_0-9]+\}\}', prose)
    if left:
        errs.append(f'unfilled placeholders: {sorted(set(left))[:4]}')
    for t in re.findall(r'<t [^>]*>', body):
        if not re.search(r'data-en="[^"]+"', t) or not re.search(r'data-es="[^"]+"', t):
            errs.append(f'label missing a translation: {t[:60]}')
            break
    en, es = len(re.findall(r'class="l en"', body)), len(re.findall(r'class="l es"', body))
    if en != es:
        errs.append(f'language blocks unbalanced: {en} en vs {es} es')
    # untrusted markup: nothing inside a code block may be a real tag except the renderer's own spans
    for pre in re.findall(r'<pre>(.*?)</pre>', body, flags=re.S):
        stray = re.findall(r'<(?!/?(?:span|code|i)\b)[a-zA-Z/!][^>]*>', pre)
        if stray:
            errs.append(f'unescaped markup inside a code block: {stray[0][:50]}')
            break
    if re.search(r'<(script|iframe|object|embed|link)\b', re.sub(r'<script type="application/json" id="rcc-state">.*?</script>', '', body, flags=re.S), flags=re.I):
        errs.append('active markup (script/iframe/object/embed/link) inside the report body')
    if re.search(r'\son[a-z]+\s*=\s*["\']', body):
        errs.append('inline event handler attribute inside the report body')
    if re.search(r'(?:src|href)\s*=\s*["\'](?:https?:)?//', doc):
        errs.append('network reference: the report must be self-contained')
    # contrast, both themes; later declarations override earlier ones
    style = ''.join(re.findall(r'<style>(.*?)</style>', doc, flags=re.S))
    dark, light = {}, {}
    for m in re.finditer(r':root\s*\{(.*?)\}', style, flags=re.S):
        dark.update(css_vars(m.group(1)))
    light.update(dark)
    for m in re.finditer(r'\[data-theme="light"\]\s*\{(.*?)\}', style, flags=re.S):
        light.update(css_vars(m.group(1)))
    for name, pal in (('dark', dark), ('light', light)):
        for fg in TEXT_VARS:
            for bg in SURFACES:
                if fg in pal and bg in pal:
                    r = contrast(pal[fg], pal[bg])
                    if r < 4.5:
                        errs.append(f'contrast {name}: --{fg} on --{bg} is {r:.2f} (< 4.5)')
    # traceability
    for i, kind in ids.items():
        if kind == 'prompts':
            n = len(re.findall(rf'href="#[a-z]+:{re.escape(i)}"', body))
            if f'id="{i}"' not in body:
                errs.append(f'{i}: prompt not rendered')
            elif n < 1:
                errs.append(f'{i}: prompt is never linked (index or finding)')
        elif f'id="{i}"' not in body:
            errs.append(f'{i}: no row anchor in the report')
    # depth floor on the decision tabs
    def size(tab):
        m = re.search(rf'<section role="tabpanel" id="{tab}".*?</section>', body, flags=re.S)
        return len(re.sub(r'<svg.*?</svg>|<[^>]+>', '', m.group(0), flags=re.S)) if m else None
    v = size('viol')
    for tab in ('paths', 'target', 'dist'):
        s = size(tab)
        if s is None:
            errs.append(f'decision tab missing: {tab}')
        elif v and s < 0.5 * v:
            warns.append(f'decision tab {tab} is thin: {s} chars of text vs {v} in Violations')
        if s is not None and not re.search(rf'<section role="tabpanel" id="{tab}".*?<figure', body, flags=re.S):
            warns.append(f'decision tab {tab} has no figure')
    figs = body.count('<figure')
    if figs < 10:
        warns.append(f'{figs} figures; the target is 10–14')


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('--state', required=True)
    ap.add_argument('--html')
    ap.add_argument('--content')
    a = ap.parse_args()
    errs, warns = [], []
    st = load_json(a.state)
    ids = check_state(st, errs, warns)
    if a.content:
        c = load_json(a.content)
        tabs = [t.get('id') for t in c.get('tabs', [])]
        for need in ('arch', 'stack', 'viol', 'ready', 'owasp', 'deliv', 'paths', 'target', 'docs', 'road', 'dist'):
            if need not in tabs:
                errs.append(f'content: required tab missing: {need}')
        if not c.get('limitations'):
            errs.append('content: no limitations listed')
        for t in c.get('tabs', []):
            if not t.get('summary'):
                warns.append(f'content: tab {t.get("id")} has no summary')
            if not any(b.get('type') in ('snippet', 'output', 'diff') for b in t.get('blocks', [])) and t.get('id') not in ('paths', 'target', 'road', 'dist'):
                warns.append(f'content: tab {t.get("id")} shows no code or command output')
    if a.html:
        with open(a.html, encoding='utf-8') as f:
            check_html(f.read(), st, ids, errs, warns)
    for w in warns:
        print('warn ', w)
    for e in errs:
        print('ERROR', e)
    print(f'{len(errs)} error(s), {len(warns)} warning(s)')
    return 1 if errs else 0


if __name__ == '__main__':
    sys.exit(main())
