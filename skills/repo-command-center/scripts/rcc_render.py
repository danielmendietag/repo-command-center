#!/usr/bin/env python3
"""Render a command-center report from the record.

    rcc_render.py --state reports/rcc-state.json --content reports/rcc-content-DATE.json \
                  --root . [--lang en|es|both] [--md] [--prompts] [--out-dir reports]

The model writes the content file once; this script produces every rendering of it.
Nothing here calls the network. All text from the content and state files is escaped.
"""
import argparse
import json
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import rcc_svg
from rcc_lib import (BAND_HOURS, SEVERITY, TAB_ORDER, Ids, effort_hours, esc, has_lang, inline, inline_md, load_json,
                     pick, read_snippet, safe_code)

TAB_TITLES = {'arch': ('Architectural Overview', 'Panorama arquitectónico'), 'stack': ('Tech Stack', 'Stack técnico'),
              'viol': ('Violations & Architectural Drift', 'Violaciones y deriva arquitectónica'),
              'ready': ('Release Readiness', 'Preparación para release'), 'owasp': ('OWASP Top 10 Posture', 'Postura OWASP Top 10'),
              'deliv': ('Next Deliverables', 'Próximos entregables'), 'store': ('Store Governance & TestFlight Readiness', 'Gobernanza de tienda y TestFlight'),
              'paths': ('Current Picture & Pathways Forward', 'Situación actual y rutas a seguir'), 'target': ('The 100% Target', 'La meta del 100%'),
              'docs': ('Usage & Documentation', 'Uso y documentación'), 'road': ('Roadmap', 'Hoja de ruta'),
              'dist': ('Distribution Model', 'Modelo de distribución'), 'integ': ('Platform Integrations', 'Integraciones de plataforma'),
              'brief': ('Repo Briefing', 'Briefing del repositorio')}
L10N = {
    'eyebrow': ('Repository Command Center', 'Centro de mando del repositorio'), 'readiness': ('Readiness', 'Preparación'),
    'critical': ('Critical', 'Críticos'), 'prs': ('Open PRs', 'PRs abiertos'), 'coverage': ('Coverage', 'Cobertura'),
    'violations': ('Violations', 'Violaciones'), 'gaps': ('Structural gaps', 'Brechas estructurales'),
    'limits': ('What this analysis could not see', 'Lo que este análisis no pudo observar'),
    'banner': ('Generated without the context interview. Lifecycle, capacity, dates and intent are inferred; treat every judgment below as provisional.',
               'Generado sin la entrevista de contexto. Ciclo de vida, capacidad, fechas e intención son inferidos; toma cada juicio como provisional.'),
    'addressing': ('Addressing this', 'Cómo abordarlo'), 'prompt': ('prompt', 'prompt'), 'prompts': ('prompts', 'prompts'),
    'briefing_ref': ('Each assumes the Repo Briefing has been pasted first. Prompt bodies are in English.',
                     'Cada uno asume que el Briefing del repo se pegó primero. Los cuerpos de los prompts están en inglés.'),
    'depends': ('depends', 'depende de'), 'none': ('none', 'ninguna'), 'evidence': ('Evidence', 'Evidencia'),
    'brief_sub': ('The shared context every prompt assumes. Paste it once at the start of a working session, then paste individual prompts. These are drafts to choose from, not a queue to run unattended.',
                  'El contexto compartido que asume cada prompt. Pégalo una vez al inicio de la sesión y luego pega los prompts individuales. Son borradores para elegir, no una cola para ejecutar sin supervisión.'),
    'brief_first': ('Repo briefing — paste first', 'Briefing — pegar primero'), 'index': ('Prompt index', 'Índice de prompts'),
    'id': ('ID', 'ID'), 'title': ('Title', 'Título'), 'tab': ('Tab', 'Tab'), 'severity': ('Severity', 'Severidad'), 'effort': ('Effort', 'Esfuerzo'),
    'depends_on': ('Depends on', 'Depende de'), 'closes': ('Closes', 'Cierra'), 'status': ('Status', 'Estado'), 'location': ('Location', 'Ubicación'),
    'confidence': ('Confidence', 'Confianza'), 'finding': ('Finding', 'Hallazgo'), 'verify': ('Verify → last result', 'Verify → último resultado'),
    'phase': ('Phase', 'Fase'), 'count': ('Count', 'Cantidad'), 'unscoped': ('Unscoped', 'Sin alcance'), 'total': ('Total', 'Total'),
    'traces': ('Traces to', 'Se traza a'), 'current': ('Current state', 'Estado actual'), 'target': ('Target state', 'Estado objetivo'),
    'open': ('open', 'abierto'), 'done': ('done', 'hecho'), 'stale': ('stale', 'obsoleto'), 'unchecked': ('unchecked', 'sin verificar'),
    'obsolete': ('obsolete', 'descartado'), 'new': ('new', 'nuevo'), 'runs_open': ('runs open', 'corridas abierto'),
    'now': ('Now', 'Ahora'), 'next': ('Next', 'Después'), 'later': ('Later', 'Más adelante'),
    'theme': ('Light', 'Claro'), 'state_file': ('canonical record', 'registro canónico'), 'missing': ('missing piece', 'pieza faltante'),
}
ST_PILL = {'open': 'warn', 'done': 'ok', 'stale': 'warn', 'unchecked': 'na', 'obsolete': 'na'}


class Renderer:
    def __init__(self, state, content, root, lang):
        self.state, self.content, self.root, self.lang = state, content, root, lang
        self.langs = ['en', 'es'] if lang == 'both' else [lang]
        self.ids = Ids(state)
        self.missing_es = 0
        self.fig = 0
        self.problems = []
        self.prompts = sorted(state.get('prompts', []), key=lambda p: p['id'])
        self.by_id = {i['id']: i for i in state.get('findings', []) + state.get('structuralGaps', []) + self.prompts}

    # ---- language plumbing
    def lab(self, key_or_pair):
        en, es = L10N[key_or_pair] if isinstance(key_or_pair, str) else key_or_pair
        if self.lang == 'both':
            return f'<t data-en="{esc(en)}" data-es="{esc(es)}"></t>'
        return esc(en if self.lang == 'en' else es)

    def _one(self, s, lang):
        if lang == 'es' and not has_lang(s, 'es') and pick(s, 'en').strip():
            self.missing_es += 1
        return inline(pick(s, lang), lang, self.ids)

    def text(self, s, wrap='{}', tag='div'):
        """Render a string in the chosen language(s). `wrap` is a format string around it."""
        if self.lang != 'both':
            return wrap.format(self._one(s, self.lang))
        return ''.join(f'<{tag} class="l {l}">{wrap.format(self._one(s, l))}</{tag}>' for l in self.langs)

    def title_of(self, item, lang=None):
        t = item.get('title', '')
        d = t if isinstance(t, dict) else {'en': t, 'es': item.get('title_es', '')}
        return d if lang is None else pick(d, lang)

    def ref(self, i):
        tab = self.ids.home.get(i)
        return f'<a class="xref" href="#{tab}:{esc(i)}">{esc(i)}</a>' if tab else esc(i)

    def refs(self, ids):
        return ' · '.join(self.ref(i) for i in ids) or '—'

    def sev(self, s):
        k, en, es = SEVERITY.get(s, ('na', s or '—', s or '—'))
        return f'<span class="pill {k}">{self.lab((en, es))}</span>'

    def status(self, st):
        return f'<span class="pill {ST_PILL.get(st, "na")}">{self.lab(st if st in L10N else (st, st))}</span>'

    # ---- blocks
    def table(self, heads, rows, ids=None, raw=False):
        h = ''.join(f'<th>{self.lab(hd) if raw else self.text(hd, tag="span")}</th>' for hd in heads)
        out = ''
        for n, r in enumerate(rows):
            rid = ids[n] if ids and n < len(ids) and ids[n] else None
            out += f'<tr{f" id={chr(34)}{esc(rid)}{chr(34)}" if rid else ""}>' + ''.join(
                f'<td>{c if raw else self.text(c, tag="span")}</td>' for c in r) + '</tr>'
        return f'<table><thead><tr>{h}</tr></thead><tbody>{out}</tbody></table>'

    def code_block(self, fname, loc, tag, rows_html, caption):
        return (f'<div class="code"><div class="code-hd"><span class="fname">{esc(fname)}</span><span class="loc">{esc(loc)}</span>'
                + (f'<span class="tagline">{esc(tag)}</span>' if tag else '') +
                f'<button class="copy" type="button">Copy</button></div><pre>{rows_html}</pre>'
                + (f'<div class="cap">{self.text(caption)}</div>' if caption else '') + '</div>')

    def block(self, b, tab):
        k = b.get('type')
        if k == 'p':
            cls = ' class="sub"' if b.get('sub') else ''
            return self.text(b['text'], f'<p{cls}>{{}}</p>')
        if k == 'h3':
            anchor = f' id="{esc(b["id"])}"' if b.get('id') else ''
            return f'<h3{anchor}>{self.text(b["text"], tag="span")}</h3>'
        if k == 'card':
            return f'<div class="card">{self.text(b["text"])}</div>'
        if k == 'cards':
            return '<div class="grid">' + ''.join(f'<div class="card">{self.text(c)}</div>' for c in b['items']) + '</div>'
        if k == 'list':
            return '<ul>' + ''.join(f'<li>{self.text(i, tag="span")}</li>' for i in b['items']) + '</ul>'
        if k == 'table':
            return self.table(b['head'], b['rows'], b.get('ids'))
        if k == 'snippet':
            try:
                rel, rows = read_snippet(self.root, b)
            except (OSError, ValueError) as err:
                self.problems.append(f'{tab}: snippet {b.get("file")}: {err}')
                return ''
            body = ''.join(f'<span class="row{" hl" if hl else ""}"><span class="ln">{n}</span>{safe_code(t)}</span>' for n, t, hl in rows)
            return self.code_block(rel, f'L{rows[0][0]}–{rows[-1][0]}', b.get('tag'), body, b.get('caption'))
        if k == 'output':
            body = ''.join(f'<span class="row">{safe_code(l)}</span>' for l in str(b.get('text', '')).rstrip('\n').split('\n'))
            return self.code_block(b.get('title', ''), b.get('loc', 'command output'), b.get('tag'), body, b.get('caption'))
        if k == 'diff':
            body = ''.join(f'<span class="row {"add" if l.startswith("+") else "del" if l.startswith("-") else ""}">{safe_code(l)}</span>'
                           for l in str(b.get('text', '')).rstrip('\n').split('\n'))
            return self.code_block(b.get('title', ''), b.get('loc', 'proposed'), b.get('tag'), body, b.get('caption'))
        if k == 'figure':
            self.fig += 1
            try:
                svgs = {l: rcc_svg.draw(b['kind'], f'f{self.fig}-{l}', l, b.get('data'), self.state) for l in self.langs}
            except (KeyError, ValueError, TypeError, IndexError) as err:
                self.problems.append(f'{tab}: figure {b.get("kind")}: {err!r}')
                return ''
            inner = svgs[self.lang] if self.lang != 'both' else ''.join(f'<div class="l {l}">{svgs[l]}</div>' for l in self.langs)
            return f'<figure class="anim">{inner}<figcaption>{self.text(b.get("caption", ""))}</figcaption></figure>'
        if k == 'auto':
            return self.auto(b, tab)
        self.problems.append(f'{tab}: unknown block type {k!r}')
        return ''

    def auto(self, b, tab):
        what = b.get('what')
        st = self.state
        if what in ('findings', 'gaps'):
            items = [f for f in st.get('findings', []) if f.get('tab', 'viol') == b.get('tab', tab)] if what == 'findings' else st.get('structuralGaps', [])
            rows = []
            for f in items:
                v = f.get('verify', {})
                age = f' <span class="prompt-meta">{f["runsOpen"]} {self.lab("runs_open")}</span>' if f.get('runsOpen', 1) > 1 and f.get('status') == 'open' else ''
                locs = '<br>'.join(f'<code>{esc(l)}</code>' for l in f.get('locations', [])) or esc(f.get('implies', '—'))
                conf = f.get('confidence')
                rows.append([f'<b>{esc(f["id"])}</b>', self.text(self.title_of(f), tag='span') + age, locs,
                             self.sev(f.get('severity')) + (inline('{conf:%s}' % conf, self.langs[0], self.ids) if conf in ('hi', 'med', 'lo') and self.lang != 'both'
                                                             else (self.text('{conf:%s}' % conf, tag='span') if conf in ('hi', 'med', 'lo') else '')),
                             f'<code>{esc(v.get("cmd", "—"))}</code> → <code>{esc(v.get("lastResult", "")) or "∅"}</code>',
                             self.status(f.get('status', 'open')), self.refs(f.get('prompts', []))])
            return self.table(['id', 'finding' if what == 'findings' else 'missing', 'location', 'severity', 'verify', 'status', 'prompt'],
                              rows, [f['id'] for f in items], raw=True)
        if what == 'prompt-index':
            names = {t[0]: (t[2], t[3]) for t in TAB_ORDER}
            rows = [[self.ref(p['id']), self.text(self.title_of(p), tag='span'),
                     f'<a class="xref" href="#{p.get("tab", "brief")}">{self.lab(names.get(p.get("tab"), ("—", "—")))}</a>', self.sev(p.get('severity')),
                     esc(p.get('effort', '?')), ', '.join(self.ref(d) for d in p.get('dependsOn', [])) or '—', self.refs(p.get('findings', [])),
                     self.status(p.get('status', 'open'))] for p in self.prompts]
            return self.table(['id', 'title', 'tab', 'severity', 'effort', 'depends_on', 'closes', 'status'], rows, raw=True)
        if what == 'effort-totals':
            rows, alls = [], []
            for ph in ('now', 'next', 'later'):
                ids_ = [p['id'] for p in self.prompts if p.get('phase') == ph and p.get('status', 'open') == 'open']
                alls += ids_
                hrs, unk = effort_hours(ids_, self.prompts)
                rows.append([self.lab(ph), self.refs(ids_), str(len(ids_)), f'{hrs:g}h', str(len(unk))])
            hrs, unk = effort_hours(alls, self.prompts)
            rows.append([f'<b>{self.lab("total")}</b>', '', str(len(alls)), f'<b>{hrs:g}h</b>', str(len(unk))])
            return self.table(['phase', 'prompts', 'count', 'effort', 'unscoped'], rows, raw=True)
        if what == 'target':
            tg = b.get('targets', {})
            rows = [[self.ref(i['id']), self.text(self.title_of(i), tag='span'), self.text(tg.get(i['id'], '—'), tag='span'), self.refs(i.get('prompts', []))]
                    for i in st.get('findings', []) + st.get('structuralGaps', []) if i.get('status', 'open') != 'done']
            return self.table(['traces', 'current', 'target', 'prompt'], rows, raw=True)
        self.problems.append(f'{tab}: unknown auto block {what!r}')
        return ''

    def prompt_html(self, p):
        st = p.get('status', 'open')
        deps = ', '.join(esc(d) for d in p.get('dependsOn', [])) or self.lab('none')
        src = {'observed': 'obs', 'inferred': 'inf', 'from user': 'usr'}.get(p.get('source'), 'obs')
        k, sen, ses = SEVERITY.get(p.get('severity'), ('na', '—', '—'))
        badge = f'<span class="st {st}">{self.lab(st)}</span>' if st in ('done', 'stale') else ''
        return (f'<details class="prompt{" done" if st == "done" else ""}" id="{esc(p["id"])}"><summary><span class="prompt-id">{esc(p["id"])}</span>'
                f'<span class="prompt-ttl">{self.text(self.title_of(p), tag="span")}</span>{badge}'
                f'<span class="prompt-meta">{self.lab((sen, ses))} · {esc(p.get("effort", "?"))} · {self.lab("depends")} {deps}</span>'
                f'{inline("{" + src + "}", self.langs[0], self.ids) if self.lang != "both" else self.text("{" + src + "}", tag="span")}'
                f'<button class="copy" type="button">Copy</button></summary><div class="prompt-body"><pre><code>{safe_code(p.get("body", ""))}</code></pre>'
                f'<p class="actions-note">{self.lab("evidence")}: {self.refs(p.get("findings", []))}</p></div></details>')

    def actions(self, tab):
        ps = [p for p in self.prompts if p.get('tab') == tab['id']]
        if not ps:
            return ''
        note = self.text(tab['note'], '<p class="actions-note">{}</p>') if tab.get('note') else ''
        return (f'<div class="actions-h">{self.lab("addressing")} — {len(ps)} {self.lab("prompts" if len(ps) > 1 else "prompt")}</div>{note}'
                f'<p class="briefing-ref">{self.lab("briefing_ref")}</p>' + ''.join(self.prompt_html(p) for p in ps))

    # ---- document
    def html(self, shell):
        c, st = self.content, self.state
        run = st['runs'][-1]
        head = shell[:shell.index('<div class="app">')].replace('{{REPO_NAME}}', esc(st.get('repo', '')))
        tail = shell[shell.index('<script>\n(function(){'):]
        pal = c.get('palette') or {}
        css = ''
        for theme, sel in (('dark', ':root'), ('light', '[data-theme="light"]')):
            vars_ = pal.get(theme) or {}
            if vars_:
                css += sel + '{' + ';'.join(f'--{re.sub(r"[^a-z0-9-]", "", k)}:{re.sub(r"[^#a-zA-Z0-9(),.% ]", "", str(v))}' for k, v in vars_.items()) + '}'
        if css:
            head = head.replace('</style>', css + '\n</style>', 1)
        single = self.lang != 'both'
        if single:
            head = head.replace('<html lang="en">', f'<html lang="{self.lang}">').replace('data-lang="en"', f'data-lang="{self.lang}"')
        tabs = {t['id']: t for t in c.get('tabs', [])}
        tabs['brief'] = {'id': 'brief', 'blocks': []}
        order = [t for t in TAB_ORDER if t[0] in tabs]
        ow = run.get('owasp', {})
        flags = {'viol': (run.get('violations'), 'bad' if run.get('criticals') else 'warn'), 'owasp': ((ow.get('fail', 0) + ow.get('risk', 0)) or None, 'bad' if ow.get('fail') else 'warn')}
        h = head + '<div class="app">\n<nav class="rail" role="tablist" aria-label="Report sections">'
        h += f'<div class="rail-brand"><div class="nm">{esc(st.get("repo", ""))}</div><div class="sb">{self.text(c.get("platform", ""), tag="span")} · {esc(run.get("date", ""))}</div></div>'
        for n, (tid, num, en, es) in enumerate(order):
            fl = flags.get(tid)
            h += (f'<button class="tab" role="tab" aria-selected="{"true" if n == 0 else "false"}" data-tab="{tid}"><span class="num">{num}</span>{self.lab((en, es))}'
                  + (f'<span class="flag {fl[1]}">{esc(fl[0])}</span>' if fl and fl[0] else '') + '</button>')
        h += '<div class="rail-sp"></div><div class="toggles"><button class="tg" id="theme-tg" type="button" aria-label="Toggle theme">◐ <span id="theme-lbl">Light</span></button>'
        h += ('<button class="tg" id="lang-tg" type="button" aria-label="Cambiar idioma"' + (' hidden style="display:none"' if single else '') + '>⇄ <span id="lang-lbl">ES</span></button>')
        h += '</div></nav>\n<div class="main">\n<header>'
        h += f'<div class="eyebrow">{self.lab("eyebrow")}</div><h1>{esc(st.get("repo", ""))}</h1>'
        meta = [self.text(m, tag='span') for m in c.get('meta', [])] + [esc(run.get('date', '')), esc(run.get('commit') or '—')]
        h += '<div class="meta">' + ' · '.join(meta) + '</div>' + self.text(c.get('purpose', ''), '<p class="purpose">{}</p>')
        def cls(v, good, mid):
            return 'na' if not isinstance(v, (int, float)) else 'ok' if good(v) else 'warn' if mid(v) else 'bad'
        rd = run.get('readiness')
        gaps = len([g for g in st.get('structuralGaps', []) if g.get('status', 'open') == 'open'])
        badges = [('readiness', f'{rd}%' if isinstance(rd, (int, float)) else 'n/a', cls(rd, lambda v: v >= 75, lambda v: v >= 50)),
                  ('critical', run.get('criticals', 'n/a'), cls(run.get('criticals'), lambda v: v == 0, lambda v: False)),
                  ('prs', c.get('openPrs', 'n/a'), ''), ('coverage', run.get('coverage', 'n/a'), 'na' if run.get('coverage') in (None, 'n/a') else ''),
                  ('violations', run.get('violations', 'n/a'), cls(run.get('violations'), lambda v: v == 0, lambda v: v < 10)),
                  ('gaps', gaps, cls(gaps, lambda v: v == 0, lambda v: v < 3))]
        h += '<div class="badges">' + ''.join(f'<div class="badge"><div class="k">{self.lab(k)}</div><div class="v {cl}">{esc(v)}</div></div>' for k, v, cl in badges) + '</div>'
        if c.get('delta'):
            d = c['delta']
            items = ''.join(f'<span class="d-item">{self.text(i["label"], tag="span")} <b>{esc(i.get("from", ""))} → {esc(i.get("to", ""))}</b> '
                            f'<span class="{"up" if i.get("improved") else "down"}">{esc(i.get("mark", ""))}</span></span>' for i in d.get('items', []))
            h += f'<div class="delta">{items}<span class="d-sub">{self.text(d.get("sub", ""), tag="span")}</span></div>'
        if c.get('interviewSkipped'):
            h += f'<div class="banner">{self.lab("banner")}</div>'
        lim = c.get('limitations', [])
        if lim:
            h += f'<div class="limits"><h4>{self.lab("limits")}</h4><ul>' + ''.join(f'<li>{self.text(l, tag="span")}</li>' for l in lim) + '</ul></div>'
        h += '</header>\n'
        emb = {'schema': st.get('schema'), 'generated': run.get('date'), 'commit': run.get('commit'),
               **{k: run.get(k) for k in ('readiness', 'criticals', 'violations', 'coverage', 'owasp', 'owaspEdition', 'skillVersion')},
               'ledger': [{'id': i['id'], 'title': self.title_of(i, 'en'), 'status': i.get('status', 'open'), 'firstSeen': i.get('firstSeen')}
                          for i in st.get('findings', []) + st.get('structuralGaps', []) + self.prompts], 'retiredIds': st.get('retiredIds', [])}
        h += '<script type="application/json" id="rcc-state">\n' + json.dumps(emb, ensure_ascii=False).replace('<', '\\u003c').replace('>', '\\u003e').replace('&', '\\u0026') + '\n</script>\n'
        for n, (tid, num, en, es) in enumerate(order):
            tab = tabs[tid]
            h += f'<section role="tabpanel" id="{tid}"{" class=" + chr(34) + "active" + chr(34) if n == 0 else ""}>'
            h += '<h2>' + (self.text(tab['title'], tag='span') if tab.get('title') else self.lab(TAB_TITLES[tid])) + '</h2>'
            if tid == 'ready' and isinstance(rd, (int, float)):
                sc = tab.get('score', {})
                h += (f'<div class="score"><span class="n">{rd}%</span><span class="lbl">{self.text(sc.get("label", ""), tag="span")}</span></div>'
                      f'<div class="bar"><span data-w="{rd}" style="width:{rd}%"></span></div>' + self.text(sc.get('reasoning', ''), '<div class="reasoning">{}</div>'))
            if tid == 'brief':
                h += self.text({'en': L10N['brief_sub'][0], 'es': L10N['brief_sub'][1]}, '<p class="sub">{}</p>')
                h += (f'<details class="prompt" open><summary><span class="prompt-ttl">{self.lab("brief_first")}</span><button class="copy" type="button">Copy</button></summary>'
                      f'<div class="prompt-body"><pre><code>{safe_code(st.get("briefing", ""))}</code></pre></div></details>')
                h += f'<h3>{self.lab("index")}</h3>' + self.auto({'what': 'prompt-index'}, 'brief')
                h += f'<p class="actions-note">{self.lab("state_file")}: <code>reports/rcc-state.json</code></p>'
            if tab.get('summary'):
                h += self.text(tab['summary'], '<p class="sub">{}</p>')
            h += ''.join(self.block(b, tid) for b in tab.get('blocks', [])) + self.actions(tab) + '</section>\n'
        foot = [esc(st.get('repo', '')) + ' · ' + esc(run.get('commit') or '—') + ' · ' + esc(run.get('date', '')),
                self.text(pal.get('source', {'en': 'Palette: shell defaults — no design system detected.', 'es': 'Paleta: valores por defecto del shell — no se detectó sistema de diseño.'}), tag='span')
                + ' · ' + self.text(c.get('generationNote', ''), tag='span') + f' · skill {esc(run.get("skillVersion", "?"))} · OWASP {esc(run.get("owaspEdition", "?"))}']
        h += f'<footer><span>{foot[0]}</span><span>{foot[1]}</span></footer>\n</div>\n</div>\n' + tail
        return h

    # ---- markdown mirror (English)
    def md_block(self, b):
        k = b.get('type')
        m = lambda s: inline_md(pick(s, 'en'))
        if k == 'p':
            return m(b['text']) + '\n'
        if k == 'h3':
            return f'### {m(b["text"])}\n'
        if k == 'card':
            return m(b['text']) + '\n'
        if k == 'cards':
            return '\n'.join('- ' + m(c).replace('\n\n', ' ') for c in b['items']) + '\n'
        if k == 'list':
            return '\n'.join('- ' + m(c) for c in b['items']) + '\n'
        if k == 'table':
            cell = lambda c: m(c).replace('|', '\\|').replace('\n', ' ')
            return ('| ' + ' | '.join(cell(h) for h in b['head']) + ' |\n|' + '---|' * len(b['head']) + '\n'
                    + ''.join('| ' + ' | '.join(cell(c) for c in r) + ' |\n' for r in b['rows']))
        if k == 'snippet':
            try:
                rel, rows = read_snippet(self.root, b)
            except (OSError, ValueError):
                return ''
            return f'`{rel}` L{rows[0][0]}–{rows[-1][0]}' + (f' · {b["tag"]}' if b.get('tag') else '') + '\n\n````\n' + '\n'.join(t for _, t, _ in rows) + f'\n````\n\n_{m(b.get("caption", ""))}_\n'
        if k in ('output', 'diff'):
            return f'`{b.get("title", "")}`\n\n````{"diff" if k == "diff" else ""}\n{str(b.get("text", "")).rstrip()}\n````\n\n_{m(b.get("caption", ""))}_\n'
        if k == 'figure':
            mer = f'\n```mermaid\n{b["mermaid"].strip()}\n```\n' if b.get('mermaid') else ''
            return f'**Figure ({b.get("kind")}).** {m(b.get("caption", ""))}\n{mer}'
        if k == 'auto':
            st, what = self.state, b.get('what')
            if what in ('findings', 'gaps'):
                items = [f for f in st.get('findings', []) if f.get('tab', 'viol') == b.get('tab', b.get('_tab'))] if what == 'findings' else st.get('structuralGaps', [])
                return ('| ID | Finding | Location | Severity | Status | Prompt |\n|---|---|---|---|---|---|\n' + ''.join(
                    f'| {f["id"]} | {self.title_of(f, "en")} | {", ".join(f.get("locations", [])) or f.get("implies", "")} | {f.get("severity", "")} | {f.get("status", "open")} | {", ".join(f.get("prompts", []))} |\n'
                    for f in items)).replace('\n|', '\n|')
            if what == 'prompt-index':
                return ('| ID | Title | Tab | Severity | Effort | Depends on | Closes | Status |\n|---|---|---|---|---|---|---|---|\n' + ''.join(
                    f'| {p["id"]} | {self.title_of(p, "en")} | {p.get("tab", "")} | {p.get("severity", "")} | {p.get("effort", "")} | {", ".join(p.get("dependsOn", [])) or "—"} | {", ".join(p.get("findings", []))} | {p.get("status", "open")} |\n'
                    for p in self.prompts))
            if what == 'effort-totals':
                out = '| Phase | Prompts | Effort |\n|---|---|---|\n'
                for ph in ('now', 'next', 'later'):
                    ids_ = [p['id'] for p in self.prompts if p.get('phase') == ph and p.get('status', 'open') == 'open']
                    out += f'| {ph} | {", ".join(ids_)} | {effort_hours(ids_, self.prompts)[0]:g}h |\n'
                return out
            if what == 'target':
                tg = b.get('targets', {})
                return '| Traces to | Current | Target | Prompt |\n|---|---|---|---|\n' + ''.join(
                    f'| {i["id"]} | {self.title_of(i, "en")} | {m(tg.get(i["id"], "—"))} | {", ".join(i.get("prompts", []))} |\n'
                    for i in st.get('findings', []) + st.get('structuralGaps', []) if i.get('status', 'open') != 'done')
        return ''

    def markdown(self):
        c, st = self.content, self.state
        run = st['runs'][-1]
        ow = run.get('owasp', {})
        m = (f'---\nrepo: {st.get("repo")}\ndate: {run.get("date")}\ncommit: {run.get("commit")}\nreadiness: {run.get("readiness")}\ncriticals: {run.get("criticals")}\n'
             f'violations: {run.get("violations")}\nowasp: {{fail: {ow.get("fail")}, at_risk: {ow.get("risk")}, pass: {ow.get("pass")}, not_assessable: {ow.get("na")}}}\n'
             f'owasp_edition: {run.get("owaspEdition")}\nskill_version: {run.get("skillVersion")}\n---\n\n# {st.get("repo")} — Command Center\n\n{inline_md(pick(c.get("purpose", ""), "en"))}\n\n')
        if c.get('limitations'):
            m += '**What this analysis could not see**\n\n' + '\n'.join('- ' + inline_md(pick(l, 'en')) for l in c['limitations']) + '\n\n'
        tabs = {t['id']: t for t in c.get('tabs', [])}
        tabs['brief'] = {'id': 'brief', 'blocks': [{'type': 'auto', 'what': 'prompt-index'}]}
        for tid, num, en, es in TAB_ORDER:
            if tid not in tabs:
                continue
            tab = tabs[tid]
            m += f'## {num} · {inline_md(pick(tab["title"], "en")) if tab.get("title") else TAB_TITLES[tid][0]}\n\n'
            if tab.get('summary'):
                m += inline_md(pick(tab['summary'], 'en')) + '\n\n'
            if tid == 'brief':
                m += '````\n' + st.get('briefing', '').rstrip() + '\n````\n\n'
            for b in tab.get('blocks', []):
                if b.get('type') == 'auto':
                    b = dict(b, _tab=tid)
                piece = self.md_block(b)
                m += piece + '\n' if piece else ''
            ps = [p for p in self.prompts if p.get('tab') == tid]
            if ps:
                m += f'### Addressing this — {len(ps)} prompt(s)\n\n'
                for p in ps:
                    m += (f'#### {p["id"]} · {self.title_of(p, "en")}\n\n**Severity** {p.get("severity")} · **Effort** {p.get("effort")} · **Depends on** '
                          f'{", ".join(p.get("dependsOn", [])) or "none"} · **Closes** {", ".join(p.get("findings", []))} · **Status** {p.get("status", "open")}\n\n')
        return re.sub(r'\n{3,}', '\n\n', m)

    def prompt_files(self):
        out = {}
        for p in self.prompts:
            title = self.title_of(p, 'en')
            slug = re.sub(r'[^a-z0-9]+', '-', title.lower()).strip('-')[:48].strip('-')
            out[f'{p["id"]}-{slug}.md'] = (
                f'# {p["id"]} · {title}\n\n**Severity** {p.get("severity")} · **Effort** {p.get("effort")} · **Depends on** {", ".join(p.get("dependsOn", [])) or "none"} · '
                f'**Source** {p.get("source", "observed")} · **Closes** {", ".join(p.get("findings", []))} · **Status** {p.get("status", "open")}\n\n'
                f'## Repo briefing\n\n```\n{self.state.get("briefing", "").rstrip()}\n```\n\n## Prompt\n\n{p.get("body", "").rstrip()}\n')
        return out


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('--state', required=True)
    ap.add_argument('--content', required=True)
    ap.add_argument('--root', default='.', help='root of the audited repo; snippets are read relative to it')
    ap.add_argument('--out-dir', default=None, help='default: the directory of the state file')
    ap.add_argument('--lang', choices=['en', 'es', 'both'], default='en')
    ap.add_argument('--md', action='store_true', help='also write the Markdown mirror')
    ap.add_argument('--prompts', action='store_true', help='also write one file per prompt')
    ap.add_argument('--no-html', action='store_true')
    ap.add_argument('--shell', default=os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'assets', 'report-shell.html'))
    a = ap.parse_args()
    state, content = load_json(a.state), load_json(a.content)
    out = a.out_dir or os.path.dirname(os.path.abspath(a.state))
    os.makedirs(out, exist_ok=True)
    r = Renderer(state, content, os.path.abspath(a.root), a.lang)
    base = f'{state.get("repo", "repo")}-command-center-{state["runs"][-1].get("date", "undated")}'
    sizes = {}
    if not a.no_html:
        with open(a.shell, encoding='utf-8') as f:
            doc = r.html(f.read())
        path = os.path.join(out, base + '.html')
        open(path, 'w', encoding='utf-8').write(doc)
        sizes['html'] = len(doc.encode())
        print('wrote', path)
    if a.md:
        doc = r.markdown()
        path = os.path.join(out, base + '.md')
        open(path, 'w', encoding='utf-8').write(doc)
        sizes['md'] = len(doc.encode())
        print('wrote', path)
    if a.prompts:
        pdir = os.path.join(out, f'{state.get("repo", "repo")}-prompts')
        os.makedirs(pdir, exist_ok=True)
        files = r.prompt_files()
        for name, body in files.items():
            open(os.path.join(pdir, name), 'w', encoding='utf-8').write(body)
        sizes['prompts'] = sum(len(b.encode()) for b in files.values())
        print('wrote', pdir, f'({len(files)} files)')
    print('bytes', json.dumps(sizes))
    warn = list(r.problems)
    if r.ids.unknown:
        warn.append('unknown references: ' + ', '.join(sorted(r.ids.unknown)))
    if a.lang in ('es', 'both') and r.missing_es:
        warn.append(f'{r.missing_es} strings have no Spanish text and fell back to English')
    for w in warn:
        print('WARNING', w, file=sys.stderr)
    return 1 if r.problems or r.ids.unknown else 0


if __name__ == '__main__':
    sys.exit(main())
