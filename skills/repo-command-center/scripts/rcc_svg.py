"""Figures drawn from data. The model supplies the data; these functions draw the SVG.

Colours are CSS variables only, labels are escaped, marker ids are prefixed per figure
and per language so one document can hold many figures.
"""
from rcc_lib import BAND_HOURS, esc, pick

COL = {'accent': 'var(--accent)', 'muted': 'var(--ink3)', 'bad': 'var(--bad)', 'warn': 'var(--warn)', 'ok': 'var(--ok)', 'na': 'var(--na)'}


def _c(name):
    return COL.get(name or 'accent', COL['accent'])


def _svg(pid, w, h, body):
    defs = ''.join(
        f'<marker id="{pid}-{k}" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" orient="auto-start-reverse">'
        f'<path d="M0,0 L10,5 L0,10 z" fill="{c}"/></marker>' for k, c in COL.items())
    return (f'<svg viewBox="0 0 {w:g} {h:g}" width="100%" style="max-width:{w:g}px" role="img" font-family="inherit">'
            f'<defs>{defs}</defs>{body}</svg>')


def _t(x, y, s, size=11, fill='var(--ink2)', anchor='middle', weight=None, cls=None, i=None, mono=False):
    a = f' font-weight="{weight}"' if weight else ''
    a += f' class="{cls}"' if cls else ''
    a += f' data-i="{i}"' if i is not None else ''
    a += ' font-family="ui-monospace,Menlo,Consolas,monospace"' if mono else ''
    return f'<text x="{x:g}" y="{y:g}" text-anchor="{anchor}" font-size="{size}" fill="{fill}"{a}>{esc(s)}</text>'


def _line(pid, x1, y1, x2, y2, c='accent', dash=False, cls=None, i=None, w=1.5):
    a = ' stroke-dasharray="4,3"' if dash else ''
    a += f' class="{cls}"' if cls else ''
    a += f' data-i="{i}"' if i is not None else ''
    return (f'<line x1="{x1:g}" y1="{y1:g}" x2="{x2:g}" y2="{y2:g}" stroke="{_c(c)}" stroke-width="{w}"{a} '
            f'marker-end="url(#{pid}-{c if c in COL else "accent"})"/>')


def _clip(s, n):
    return s if len(s) <= n else s[:n - 1] + '…'


# ---- sequence: {lifelines:[S], messages:[{from,to,text:S,kind:call|return|warn|bad}]}
def sequence(pid, lang, d):
    lifes, msgs = d['lifelines'], d['messages']
    n = len(lifes)
    cw = 800 / n
    h = 70 + 34 * len(msgs) + 16
    b = ''
    for i, name in enumerate(lifes):
        cx = cw * i + cw / 2
        if i % 2 == 0:
            b += f'<rect x="{cw * i:g}" y="0" width="{cw:g}" height="{h}" fill="var(--panel)" opacity=".5"/>'
        b += f'<rect x="{cx - cw / 2 + 8:g}" y="12" width="{cw - 16:g}" height="32" rx="6" fill="var(--panel2)" stroke="var(--line)"/>'
        b += _t(cx, 33, _clip(pick(name, lang), int(cw / 7)), 11.5, 'var(--ink)', weight=600)
        b += f'<line x1="{cx:g}" y1="44" x2="{cx:g}" y2="{h - 8}" stroke="var(--line)" stroke-dasharray="3,4"/>'
    for k, m in enumerate(msgs, 1):
        y = 44 + 34 * k
        a, c = int(m['from']), int(m['to'])
        x1, x2 = cw * a + cw / 2, cw * c + cw / 2
        kind = m.get('kind', 'call')
        col = {'call': 'accent', 'return': 'muted', 'bad': 'bad', 'warn': 'warn'}.get(kind, 'accent')
        if kind in ('bad', 'warn'):
            b += f'<rect x="4" y="{y - 22}" width="792" height="30" rx="4" fill="{_c(col)}" opacity=".10"/>'
        label = f'{k} · ' + pick(m['text'], lang)
        if a == c:
            b += (f'<path class="draw" data-i="{k}" d="M{x1:g},{y - 8} h26 v12 h-20" fill="none" stroke="{_c(col)}" '
                  f'stroke-width="1.5" marker-end="url(#{pid}-{col})"/>')
            b += _t(x1 + 34, y, label, 10.5, 'var(--ink2)', 'start', cls='pop', i=k)
        else:
            b += _line(pid, x1, y, x2 - (5 if x2 > x1 else -5), y, col, dash=(kind == 'return'), cls='draw', i=k)
            b += _t((x1 + x2) / 2, y - 6, label, 10.5, 'var(--ink2)', cls='pop', i=k)
    return _svg(pid, 800, h, b)


# ---- bars: {rows:[{label:S,value:n,color,note}], max:n?}
def bars(pid, lang, d):
    rows = d['rows']
    maxv = d.get('max') or max([r['value'] for r in rows] + [1])
    labw, w = int(d.get('labelWidth', 260)), 800
    bw = w - labw - 130
    b = ''
    for n, r in enumerate(rows):
        y = 12 + n * 34
        b += _t(labw - 10, y + 16, _clip(pick(r['label'], lang), int(labw / 6.2)), 11.5, 'var(--ink)', 'end')
        b += f'<rect x="{labw}" y="{y}" width="{bw}" height="22" rx="3" fill="var(--panel2)"/>'
        b += (f'<rect class="grow" data-i="{n % 8}" x="{labw}" y="{y}" width="{max(2, bw * r["value"] / maxv):.1f}" height="22" rx="3" '
              f'fill="{_c(r.get("color"))}" opacity=".85"/>')
        b += _t(labw + bw + 8, y + 16, str(r.get('note', r['value'])), 10.5, 'var(--ink2)', 'start', mono=True)
    return _svg(pid, w, 20 + len(rows) * 34, b)


# ---- strip: {items:[{label, state:ok|warn|bad|na, sub:S}]}
def strip(pid, lang, d):
    items = d['items']
    cw = 790 / max(len(items), 1)
    b = ''
    for n, it in enumerate(items):
        x = 5 + n * cw
        col = _c(it.get('state', 'na'))
        b += f'<rect x="{x:g}" y="10" width="{cw - 7:g}" height="50" rx="5" fill="{col}" opacity=".22"/>'
        b += f'<rect x="{x:g}" y="10" width="{cw - 7:g}" height="5" rx="2" fill="{col}"/>'
        b += _t(x + (cw - 7) / 2, 36, pick(it['label'], lang), 12, 'var(--ink)', weight=600)
        b += _t(x + (cw - 7) / 2, 52, _clip(pick(it.get('sub', ''), lang), int(cw / 6.5)), 10.5, 'var(--ink2)')
    return _svg(pid, 800, 70, b)


# ---- matrix: {columns:[S], rows:[S], scores:[[per column][...]] (scores[col][row]), max:5, totalLabel:S}
def matrix(pid, lang, d):
    cols, rows, scores = d['columns'], d['rows'], d['scores']
    top = float(d.get('max', 5))
    x0, cw, rh = 230, max(110, min(150, 570 / len(cols))), 34
    b = ''
    for j, m in enumerate(cols):
        b += _t(x0 + j * cw + cw / 2, 22, _clip(pick(m, lang), int(cw / 6.3)), 11, 'var(--ink)', weight=600)
    for i, c in enumerate(rows):
        y = 34 + i * rh
        b += _t(x0 - 10, y + 21, _clip(pick(c, lang), 34), 11, 'var(--ink2)', 'end')
        for j in range(len(cols)):
            v = scores[j][i]
            b += (f'<rect class="pop" x="{x0 + j * cw + 4:g}" y="{y + 3}" width="{cw - 8:g}" height="{rh - 6}" rx="4" fill="var(--accent)" '
                  f'fill-opacity="{0.08 + 0.7 * float(v) / top:.2f}" stroke="var(--line)"/>')
            b += _t(x0 + j * cw + cw / 2, y + 21, f'{v:g}', 12, 'var(--ink)', weight=600)
    y = 34 + len(rows) * rh + 6
    b += _t(x0 - 10, y + 18, pick(d.get('totalLabel', {'en': 'Total', 'es': 'Total'}), lang), 11, 'var(--ink)', 'end', 600)
    totals = [sum(s) for s in scores]
    for j, tot in enumerate(totals):
        best = tot == max(totals)
        b += (f'<rect x="{x0 + j * cw + 4:g}" y="{y}" width="{cw - 8:g}" height="28" rx="4" fill="none" '
              f'stroke="{"var(--ok)" if best else "var(--line)"}" stroke-width="{2 if best else 1}"/>')
        b += _t(x0 + j * cw + cw / 2, y + 19, f'{tot:g}', 13, 'var(--ok)' if best else 'var(--ink)', weight=700)
    return _svg(pid, x0 + len(cols) * cw + 10, y + 40, b)


# ---- graph: {columns:n?, nodes:[{id,label:S,sub:S,col,row,tone}], edges:[{from,to,label:S,color,dash}]}
def graph(pid, lang, d):
    nodes = d['nodes']
    ncol = max(n['col'] for n in nodes) + 1
    nrow = max(n['row'] for n in nodes) + 1
    cw = min(260, 800 / ncol)
    bw, bh, rh = cw - 76, 46, 96
    pos = {}
    b = ''
    for n in nodes:
        x, y = n['col'] * cw + 38, 14 + n['row'] * rh
        pos[n['id']] = (x, y)
    for ed in d.get('edges', []):
        (x1, y1), (x2, y2) = pos[ed['from']], pos[ed['to']]
        col = ed.get('color', 'accent')
        if y1 == y2:
            sx, sy, tx, ty = (x1 + bw, y1 + bh / 2, x2 - 4, y2 + bh / 2) if x2 > x1 else (x1, y1 + bh / 2, x2 + bw + 4, y2 + bh / 2)
        elif y2 > y1:
            sx, sy, tx, ty = x1 + bw / 2, y1 + bh, x2 + bw / 2, y2 - 4
        else:
            sx, sy, tx, ty = x1 + bw / 2, y1, x2 + bw / 2, y2 + bh + 4
        b += _line(pid, sx, sy, tx, ty, col, dash=bool(ed.get('dash')), cls='draw')
        if ed.get('label'):
            if sy == ty:
                b += _t((sx + tx) / 2, sy - 7, _clip(pick(ed['label'], lang), 12), 10.5, _c(col), 'middle', 600)
            else:
                b += _t((sx + tx) / 2 + 7, (sy + ty) / 2 + 2, _clip(pick(ed['label'], lang), 34), 10.5, _c(col), 'start', 600)
    for n in nodes:
        x, y = pos[n['id']]
        tone = n.get('tone')
        stroke = _c(tone) if tone else 'var(--line)'
        dash = ' stroke-dasharray="5,4"' if n.get('dash') else ''
        b += f'<rect x="{x:g}" y="{y}" width="{bw:g}" height="{bh}" rx="6" fill="var(--panel2)" stroke="{stroke}"{dash}/>'
        lab, sub = _clip(pick(n['label'], lang), int(bw / 7)), pick(n.get('sub', ''), lang)
        if sub:
            b += _t(x + bw / 2, y + 20, lab, 12, 'var(--ink)', weight=600) + _t(x + bw / 2, y + 36, _clip(sub, int(bw / 5.8)), 10.5, 'var(--ink3)')
        else:
            b += _t(x + bw / 2, y + 28, lab, 12, 'var(--ink)', weight=600)
    return _svg(pid, ncol * cw, 14 + nrow * rh - (rh - bh) + 14, b)


# ---- timeline: {points:[{date,label:S,sub:S}]}
def timeline(pid, lang, d):
    pts = d['points']
    b = f'<line x1="40" y1="70" x2="770" y2="70" stroke="var(--ink3)" stroke-width="1.5"/>'
    step = 730 / max(len(pts), 1)
    for n, p in enumerate(pts):
        x = 40 + step * (n + 0.5)
        b += f'<circle cx="{x:g}" cy="70" r="6" fill="var(--accent)"/>'
        b += _t(x, 50, str(p.get('date', '')), 11.5, 'var(--ink)', weight=600, mono=True)
        b += _t(x, 96, _clip(pick(p['label'], lang), int(step / 6.5)), 10.5, 'var(--ink2)')
        b += _t(x, 112, _clip(pick(p.get('sub', ''), lang), int(step / 5.8)), 10.5, 'var(--ink3)')
    return _svg(pid, 800, 126, b)


# ---- gantt: drawn from the state file's prompts (phase, effort, dependsOn)
def gantt(pid, lang, d, state):
    prompts = [p for p in state.get('prompts', []) if p.get('status') != 'obsolete']
    phases = ['now', 'next', 'later']
    order = sorted(prompts, key=lambda p: (phases.index(p.get('phase', 'later')) if p.get('phase', 'later') in phases else 2, p['id']))
    x0, colw = 250, 190
    b = ''
    heads = {'now': ('Now', 'Ahora'), 'next': ('Next', 'Después'), 'later': ('Later', 'Más adelante')}
    for n, ph in enumerate(phases):
        b += f'<rect x="{x0 + n * colw}" y="8" width="{colw - 6}" height="{40 + len(order) * 28}" rx="5" fill="var(--panel)" stroke="var(--line)"/>'
        b += _t(x0 + n * colw + colw / 2 - 3, 26, heads[ph][0 if lang == 'en' else 1], 11, 'var(--ink3)', weight=600, mono=True)
    pos, seen = {}, set()
    tone = {'now': 'accent', 'next': 'warn', 'later': 'muted'}
    for n, p in enumerate(order):
        ph = p.get('phase', 'later') if p.get('phase', 'later') in phases else 'later'
        y = 40 + n * 28
        w = {0.25: 26, 1: 46, 4: 86, 16: 150}.get(BAND_HOURS.get(p.get('effort')), 60)
        slot = 12 if ph not in seen else 60 if ph == 'now' else 12
        seen.add(ph)
        x = x0 + phases.index(ph) * colw + slot
        pos[p['id']] = (x, y, w)
        title = pick(p.get('title', ''), lang) if not isinstance(p.get('title'), dict) else pick(p['title'], lang)
        if lang == 'es' and p.get('title_es'):
            title = p['title_es']
        b += _t(x0 - 10, y + 15, _clip(f'{p["id"]} · {title}', 40), 10.5, 'var(--ink2)', 'end')
        done = p.get('status') == 'done'
        b += (f'<rect class="grow" data-i="{n % 8}" x="{x}" y="{y}" width="{w}" height="20" rx="4" fill="{_c("ok" if done else tone[ph])}" '
              f'opacity="{".45" if done else ".85"}"/>')
        b += _t(x + w + 5, y + 14, ('done' if done else p.get('effort', '?')), 10.5, 'var(--ink3)', 'start', mono=True)
    for p in order:
        for dep in p.get('dependsOn', []):
            if dep in pos:
                (ax, ay, aw), (bx, by, _) = pos[dep], pos[p['id']]
                b += (f'<path d="M{ax + aw / 2:g},{ay + 20} V{by + 10} H{bx - 3}" fill="none" stroke="var(--ink3)" stroke-width="1" '
                      f'stroke-dasharray="3,3" marker-end="url(#{pid}-muted)"/>')
    return _svg(pid, x0 + 3 * colw + 70, 60 + len(order) * 28, b)


# ---- burndown: drawn from the state file (open items closed per prompt, in roadmap order)
def burndown(pid, lang, d, state):
    phases = ['now', 'next', 'later']
    prompts = sorted([p for p in state.get('prompts', []) if p.get('status') == 'open'],
                     key=lambda p: (phases.index(p.get('phase', 'later')) if p.get('phase', 'later') in phases else 2, BAND_HOURS.get(p.get('effort'), 99), p['id']))
    open_ids = {i['id'] for i in state.get('findings', []) + state.get('structuralGaps', []) if i.get('status') == 'open'}
    total = len(open_ids) or 1
    steps, cum, left, closed = [], 0.0, len(open_ids), set()
    for p in prompts:
        cum += BAND_HOURS.get(p.get('effort'), 0)
        new = (set(p.get('findings', [])) & open_ids) - closed
        closed |= new
        left -= len(new)
        steps.append((p['id'], cum, left))
    maxh = max(cum, 1)
    x0, y0, w, h = 40, 24, 720, 216
    b = (f'<line x1="{x0}" y1="{y0 + h}" x2="{x0 + w}" y2="{y0 + h}" stroke="var(--line)"/>'
         f'<line x1="{x0}" y1="{y0}" x2="{x0}" y2="{y0 + h}" stroke="var(--line)"/>')
    for g in sorted({0, total // 2, total}):
        yy = y0 + h - h * g / total
        b += _t(x0 - 8, yy + 4, str(g), 10.5, 'var(--ink3)', 'end')
        b += f'<line x1="{x0}" y1="{yy:g}" x2="{x0 + w}" y2="{yy:g}" stroke="var(--line)" stroke-dasharray="2,5"/>'
    tick = 5 if maxh > 12 else 1
    hh = 0
    while hh <= maxh:
        b += _t(x0 + w * hh / maxh, y0 + h + 16, f'{hh:g}h', 10.5, 'var(--ink3)')
        hh += tick
    dpath, rem = f'M{x0},{y0}', len(open_ids)
    for pid_, c, l in steps:
        x = x0 + w * c / maxh
        dpath += f' L{x:.1f},{y0 + h - h * rem / total:.1f} L{x:.1f},{y0 + h - h * l / total:.1f}'
        rem = l
        b += f'<circle cx="{x:.1f}" cy="{y0 + h - h * l / total:.1f}" r="3.5" fill="var(--accent)"/>'
    b += f'<path class="draw" d="{dpath}" fill="none" stroke="var(--accent)" stroke-width="2"/>'
    b += _t(x0 + 6, y0 - 8, 'open items ↓' if lang == 'en' else 'elementos abiertos ↓', 10.5, 'var(--ink3)', 'start')
    return _svg(pid, 780, 262, b)


# ---- pathways: {shared:[ids], tracks:[{key,name:S,prompts:[ids],color}]}
def pathways(pid, lang, d, state):
    by = {p['id']: p for p in state.get('prompts', [])}
    hrs = lambda i: BAND_HOURS.get(by.get(i, {}).get('effort'), 1)
    shared = d.get('shared', [])
    sh = sum(hrs(i) for i in shared)
    longest = max([sh + sum(hrs(i) for i in t['prompts']) for t in d['tracks']] + [1])
    x0 = 150
    sc = 520 / longest
    n = len(d['tracks'])
    H = 60 + n * 82
    b = _t(40, 22, 'effort hours →' if lang == 'en' else 'horas de esfuerzo →', 10.5, 'var(--ink3)', 'start')
    tick = 5 if longest > 12 else 1
    hh = 0
    while hh <= longest:
        x = x0 + hh * sc
        b += f'<line x1="{x:g}" y1="30" x2="{x:g}" y2="{H - 24}" stroke="var(--line)" stroke-dasharray="2,4"/>'
        b += _t(x, H - 10, f'{hh:g}h', 10.5, 'var(--ink3)')
        hh += tick
    mid = 30 + (H - 54) / 2
    b += f'<rect x="14" y="{mid - 22:g}" width="110" height="44" rx="6" fill="var(--panel2)" stroke="var(--accent)"/>'
    b += _t(69, mid - 3, 'Shared start' if lang == 'en' else 'Inicio común', 12, 'var(--ink)', weight=600)
    b += _t(69, mid + 13, _clip(' · '.join(shared) or '—', 16), 10.5, 'var(--ink3)')
    tones = ['ok', 'accent', 'warn', 'muted']
    for k, tr in enumerate(d['tracks']):
        y = 60 + k * 82
        col = tr.get('color', tones[k % 4])
        b += (f'<path d="M124,{mid:g} C140,{mid:g} 136,{y} {x0 + sh * sc - 4:g},{y}" fill="none" stroke="{_c(col)}" stroke-width="1.5" '
              f'marker-end="url(#{pid}-{col})"/>')
        cur = sh
        for i in tr['prompts']:
            wv = max(hrs(i) * sc - 3, 6)
            x = x0 + cur * sc
            b += f'<rect class="grow" x="{x:g}" y="{y - 12}" width="{wv:g}" height="24" rx="4" fill="{_c(col)}" opacity=".8"/>'
            if wv >= 40:
                b += _t(x + wv / 2, y + 4, i, 10.5, 'var(--bg)', weight=700)
            cur += hrs(i)
        b += _t(x0 + cur * sc + 8, y + 4, _clip(f'{tr.get("key", "")} · {pick(tr["name"], lang)} · {cur:g}h', 34), 11, 'var(--ink)', 'start', 600)
    return _svg(pid, 900, H, b)


KINDS = {'sequence': sequence, 'bars': bars, 'strip': strip, 'matrix': matrix, 'graph': graph, 'timeline': timeline}
STATE_KINDS = {'gantt': gantt, 'burndown': burndown, 'pathways': pathways}


def draw(kind, pid, lang, data, state):
    if kind in KINDS:
        return KINDS[kind](pid, lang, data or {})
    if kind in STATE_KINDS:
        return STATE_KINDS[kind](pid, lang, data or {}, state)
    raise ValueError(f'unknown figure kind: {kind}')
