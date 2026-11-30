"""Hand-laid inline SVG diagrams. Colours come from CSS variables only."""
from core import e, PROMPTS, PH, PMAP

COL = {'a': 'var(--accent)', 'm': 'var(--ink3)', 'b': 'var(--bad)', 'w': 'var(--warn)', 'o': 'var(--ok)'}


def svg(pid, w, h, body):
    defs = ''.join(
        f'<marker id="{pid}-{k}" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" orient="auto-start-reverse">'
        f'<path d="M0,0 L10,5 L0,10 z" fill="{c}"/></marker>' for k, c in COL.items())
    return (f'<svg viewBox="0 0 {w} {h}" width="100%" style="max-width:{w}px" role="img" font-family="inherit">'
            f'<defs>{defs}</defs>{body}</svg>')


def txt(x, y, s, size=11, fill='var(--ink2)', anchor='middle', weight=None, cls=None, i=None, mono=False):
    a = f' font-weight="{weight}"' if weight else ''
    a += f' class="{cls}"' if cls else ''
    a += f' data-i="{i}"' if i is not None else ''
    a += ' font-family="ui-monospace,Menlo,Consolas,monospace"' if mono else ''
    return f'<text x="{x}" y="{y}" text-anchor="{anchor}" font-size="{size}" fill="{fill}"{a}>{e(s)}</text>'


def box(x, y, w, h, label, sub=None, stroke='var(--line)', fill='var(--panel2)', ink='var(--ink)', dash=False):
    d = ' stroke-dasharray="5,4"' if dash else ''
    o = f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="6" fill="{fill}" stroke="{stroke}"{d}/>'
    if sub:
        o += txt(x + w / 2, y + h / 2 - 3, label, 12, ink, weight=600) + txt(x + w / 2, y + h / 2 + 13, sub, 10.5, 'var(--ink3)')
    else:
        o += txt(x + w / 2, y + h / 2 + 4, label, 12, ink, weight=600)
    return o


def line(pid, x1, y1, x2, y2, c='a', dash=False, cls=None, i=None, head=True, w=1.5):
    a = ' stroke-dasharray="4,3"' if dash else ''
    a += f' class="{cls}"' if cls else ''
    a += f' data-i="{i}"' if i is not None else ''
    a += f' marker-end="url(#{pid}-{c})"' if head else ''
    return f'<line x1="{x1}" y1="{y1}" x2="{x2}" y2="{y2}" stroke="{COL[c]}" stroke-width="{w}"{a}/>'


def path(pid, d, c='a', dash=False, head=True):
    a = ' stroke-dasharray="4,3"' if dash else ''
    a += f' marker-end="url(#{pid}-{c})"' if head else ''
    return f'<path d="{d}" fill="none" stroke="{COL[c]}" stroke-width="1.5"{a}/>'


def L(lang, en, es):
    return en if lang == 'en' else es


# ------------------------------------------------------------ 1 topology
def topology(lang):
    p = f'top-{lang}'
    b = ''
    b += box(20, 20, 200, 46, 'plugin.json', L(lang, 'manifest · 558 B', 'manifiesto · 558 B'))
    b += box(20, 96, 200, 46, 'INSTALL.md', L(lang, 'human-only · 91 lines', 'solo humanos · 91 líneas'))
    b += box(300, 52, 220, 62, 'SKILL.md', L(lang, 'entry point · 421 lines', 'punto de entrada · 421 líneas'), stroke='var(--accent)')
    refs = [('evidence-map', 'Step 1'), ('baseline-diff', 'Step 1'), ('state-schema', 'Step 1 · 4'), ('interview', 'Step 2'),
            ('design-system', 'Step 3'), ('tab-depth', 'Step 3'), ('diagrams', 'Step 3'), ('prompt-library', 'Step 3'),
            ('owasp-checklist', 'Step 3'), ('mobile-release', L(lang, 'mobile only', 'solo móvil')), ('output-formats', 'Step 4')]
    for n, (name, step) in enumerate(refs):
        col, row = n % 4, n // 4
        xx, yy = 20 + col * 196, 190 + row * 58
        b += box(xx, yy, 184, 44, name + '.md', step)
    b += box(608, 306, 184, 44, 'report-shell.html', L(lang, 'template · 712 lines', 'plantilla · 712 líneas'), stroke='var(--accent)')
    b += line(p, 410, 114, 410, 182, 'a')
    b += txt(418, 152, L(lang, 'reads on demand (11 refs + shell)', 'lee bajo demanda (11 refs + shell)'), 10.5, anchor='start')
    b += line(p, 220, 43, 296, 70, 'm', dash=True)
    b += txt(240, 40, L(lang, 'wraps', 'envuelve'), 10.5, anchor='start')
    b += line(p, 220, 119, 296, 96, 'm', dash=True)
    b += txt(232, 128, L(lang, 'describes', 'describe'), 10.5, anchor='start')
    # outputs
    b += f'<rect x="560" y="20" width="232" height="126" rx="6" fill="none" stroke="var(--line)" stroke-dasharray="5,4"/>'
    b += txt(676, 38, L(lang, 'written into the audited repo', 'se escribe en el repo auditado'), 10.5)
    for n, s in enumerate(['reports/rcc-state.json', 'reports/…-command-center-DATE.html', 'reports/…-command-center-DATE.md', 'reports/…-prompts/P-NN-slug.md']):
        b += txt(574, 60 + n * 22, s, 10.5, 'var(--ink)', 'start', mono=True)
    b += line(p, 520, 83, 556, 83, 'a')
    return svg(p, 812, 376, b)


# ------------------------------------------------------------ 2 layers
def layers(lang):
    p = f'lay-{lang}'
    rows = [
        (L(lang, 'Trigger', 'Disparo'), L(lang, 'frontmatter description (824 chars) · plugin.json (500, truncated)', 'description del frontmatter (824) · plugin.json (500, truncada)'), 'w'),
        (L(lang, 'Procedure', 'Procedimiento'), L(lang, 'SKILL.md Steps 0–4 · the only file always loaded', 'SKILL.md Pasos 0–4 · el único archivo siempre cargado'), None),
        (L(lang, 'Rules', 'Reglas'), L(lang, '11 reference files · loaded when a step names them', '11 archivos de referencia · se cargan cuando un paso los nombra'), None),
        (L(lang, 'Template', 'Plantilla'), L(lang, 'report-shell.html · CSS, JS, placeholders, runtime self-check', 'report-shell.html · CSS, JS, placeholders, self-check en runtime'), None),
        (L(lang, 'Execution', 'Ejecución'), L(lang, 'absent — no scripts/; the model renders, checks and verifies by hand', 'ausente — no hay scripts/; el modelo renderiza, revisa y verifica a mano'), 'b'),
        (L(lang, 'Record', 'Registro'), L(lang, 'reports/rcc-state.json in the audited repo · canonical across runs', 'reports/rcc-state.json en el repo auditado · canónico entre corridas'), None),
    ]
    b = ''
    for n, (name, desc, flag) in enumerate(rows):
        y = 14 + n * 50
        stroke = {'w': 'var(--warn)', 'b': 'var(--bad)', None: 'var(--line)'}[flag]
        dash = ' stroke-dasharray="5,4"' if flag == 'b' else ''
        b += f'<rect x="14" y="{y}" width="772" height="40" rx="6" fill="var(--panel2)" stroke="{stroke}"{dash}/>'
        b += txt(30, y + 25, name, 12, 'var(--ink)', 'start', 600)
        b += txt(150, y + 25, desc, 11, 'var(--ink2)', 'start')
        if n < len(rows) - 1:
            b += line(p, 400, y + 40, 400, y + 49, 'm', w=1)
    return svg(p, 800, 320, b)


# ------------------------------------------------------------ sequences
def seq(pid, lang, lifes, msgs, band=None):
    n = len(lifes)
    cw = 800 / n
    h = 70 + 34 * len(msgs) + 16
    b = ''
    for i, (en, es) in enumerate(lifes):
        cx = cw * i + cw / 2
        if i % 2 == 0:
            b += f'<rect x="{cw * i}" y="0" width="{cw}" height="{h}" fill="var(--panel)" opacity=".5"/>'
        b += f'<rect x="{cx - cw / 2 + 8}" y="12" width="{cw - 16}" height="32" rx="6" fill="var(--panel2)" stroke="var(--line)"/>'
        b += txt(cx, 33, L(lang, en, es), 11.5, 'var(--ink)', weight=600)
        b += f'<line x1="{cx}" y1="44" x2="{cx}" y2="{h - 8}" stroke="var(--line)" stroke-dasharray="3,4"/>'
    for k, (a, c, en, es, kind) in enumerate(msgs, 1):
        y = 44 + 34 * k
        x1, x2 = cw * a + cw / 2, cw * c + cw / 2
        col = {'call': 'a', 'ret': 'm', 'bad': 'b', 'warn': 'w'}[kind]
        if kind in ('bad', 'warn'):
            b += f'<rect x="4" y="{y - 22}" width="792" height="30" rx="4" fill="{COL[col]}" opacity=".10"/>'
        label = f'{k} · ' + L(lang, en, es)
        if a == c:
            b += f'<path class="draw" data-i="{k}" d="M{x1},{y - 8} h26 v12 h-20" fill="none" stroke="{COL[col]}" stroke-width="1.5" marker-end="url(#{pid}-{col})"/>'
            b += txt(x1 + 34, y, label, 10.5, 'var(--ink2)', 'start', cls='pop', i=k)
        else:
            b += line(pid, x1, y, x2 - (5 if x2 > x1 else -5), y, col, dash=(kind == 'ret'), cls='draw', i=k)
            b += txt((x1 + x2) / 2, y - 6, label, 10.5, 'var(--ink2)', cls='pop', i=k)
    return svg(pid, 800, h, b)


LIFES = [('You', 'Tú'), ('Claude + SKILL.md', 'Claude + SKILL.md'), ('references/ + shell', 'references/ + shell'),
         ('Target repo', 'Repo objetivo'), ('Bash (git, gh)', 'Bash (git, gh)'), ('reports/', 'reports/')]


def seq_baseline(lang):
    m = [
        (0, 1, '/repo-command-center', '/repo-command-center', 'call'),
        (1, 4, 'Step 0 · probe git, gh, az, glab, jq, cloc', 'Paso 0 · sondear git, gh, az, glab, jq, cloc', 'call'),
        (1, 2, 'read evidence-map, baseline-diff, interview', 'leer evidence-map, baseline-diff, interview', 'call'),
        (1, 3, 'Step 1 · sweep manifests, tree, docs', 'Paso 1 · barrer manifiestos, árbol, docs', 'call'),
        (1, 5, 'look for rcc-state.json / prior HTML → none = baseline', 'buscar rcc-state.json / HTML previo → nada = baseline', 'call'),
        (1, 0, 'Step 2 · interview, defaults attached (blocking)', 'Paso 2 · entrevista con defaults (bloqueante)', 'ret'),
        (0, 1, 'answers', 'respuestas', 'call'),
        (1, 2, 'read 7 more references + the 39 KB shell in full', 'leer 7 referencias más + el shell de 39 KB completo', 'warn'),
        (1, 1, 'Step 3 · judge, write every tab twice (EN + ES)', 'Paso 3 · juzgar, escribir cada tab dos veces (EN + ES)', 'warn'),
        (1, 1, 'self-check by reading own markup', 'self-check leyendo su propio markup', 'warn'),
        (1, 5, 'Step 4 · write JSON, HTML, MD mirror, prompt files', 'Paso 4 · escribir JSON, HTML, espejo MD, prompts', 'warn'),
        (1, 0, 'path + three findings', 'ruta + tres hallazgos', 'ret'),
    ]
    return seq(f'sq1-{lang}', lang, LIFES, m)


def seq_delta(lang):
    m = [
        (0, 1, '/repo-command-center (a report already exists)', '/repo-command-center (ya existe un reporte)', 'call'),
        (1, 5, 'read reports/rcc-state.json', 'leer reports/rcc-state.json', 'call'),
        (5, 1, 'findings, prompts, verify.cmd strings, ledger', 'hallazgos, prompts, cadenas verify.cmd, ledger', 'ret'),
        (1, 4, 'execute each verify.cmd as written in the file', 'ejecutar cada verify.cmd tal como está en el archivo', 'bad'),
        (4, 1, 'output → compare with expectResolved', 'salida → comparar con expectResolved', 'ret'),
        (1, 4, 'git log / diff since the recorded commit', 'git log / diff desde el commit registrado', 'call'),
        (1, 3, 'sweep for new findings', 'barrer en busca de hallazgos nuevos', 'call'),
        (1, 1, 'match before numbering; never reuse an ID', 'emparejar antes de numerar; nunca reusar un ID', 'call'),
        (1, 5, 'overwrite rcc-state.json; write new HTML, MD, prompts', 'sobrescribir rcc-state.json; nuevo HTML, MD, prompts', 'call'),
        (1, 0, 'what landed, what regressed, what is new', 'qué aterrizó, qué retrocedió, qué es nuevo', 'ret'),
    ]
    return seq(f'sq2-{lang}', lang, LIFES, m)


# ------------------------------------------------------------ stack topology
def stack_topo(lang):
    p = f'stk-{lang}'
    b = box(20, 96, 150, 50, L(lang, 'You', 'Tú'), L(lang, 'slash or plain language', 'slash o lenguaje natural'))
    b += box(230, 80, 200, 82, L(lang, 'Local harness', 'Harness local'), L(lang, 'model + skill loader', 'modelo + cargador de skills'), stroke='var(--accent)')
    b += box(230, 196, 200, 46, '~/.claude/skills/…', L(lang, 'installed copy (identical)', 'copia instalada (idéntica)'))
    tools = [('Read · Glob · Grep', L(lang, 'used', 'en uso'), 'o'), ('Write', L(lang, 'used · reports/ only', 'en uso · solo reports/'), 'o'),
             ('Bash', L(lang, 'used · unrestricted', 'en uso · sin restricción'), 'w'), ('WebFetch', L(lang, 'granted · no instruction uses it', 'otorgado · ninguna instrucción lo usa'), 'w')]
    for n, (nm, sub, c) in enumerate(tools):
        b += box(500, 14 + n * 58, 190, 46, nm, sub, stroke=COL[c])
        b += line(p, 430, 121, 496, 37 + n * 58, 'm', w=1)
    ext = [('git', L(lang, 'local history', 'historial local')), ('gh · az · glab', L(lang, 'optional · ambient auth', 'opcional · auth del entorno')),
           ('jq · cloc', L(lang, 'probed, optional', 'sondeados, opcionales'))]
    for n, (nm, sub) in enumerate(ext):
        b += box(730, 110 + n * 56, 160, 44, nm, sub, dash=True)
    b += line(p, 690, 153, 726, 132, 'm', w=1)
    b += line(p, 690, 153, 726, 188, 'm', w=1)
    b += line(p, 690, 153, 726, 244, 'm', w=1)
    b += line(p, 170, 121, 226, 121, 'a')
    b += line(p, 330, 196, 330, 166, 'a')
    b += txt(338, 184, L(lang, 'loads', 'carga'), 10.5, anchor='start')
    return svg(p, 910, 290, b)


# ------------------------------------------------------------ token bars
def hbars(pid, lang, rows, unit, maxv=None, labw=250):
    maxv = maxv or max(r[1] for r in rows)
    w = 800
    bw = w - labw - 120
    b = ''
    for n, (lab, v, c, note) in enumerate(rows):
        y = 12 + n * 34
        b += txt(labw - 10, y + 16, L(lang, *lab), 11.5, 'var(--ink)', 'end')
        b += f'<rect x="{labw}" y="{y}" width="{bw}" height="22" rx="3" fill="var(--panel2)"/>'
        b += f'<rect class="grow" data-i="{n}" x="{labw}" y="{y}" width="{max(2, bw * v / maxv):.1f}" height="22" rx="3" fill="{COL[c]}" opacity=".85"/>'
        b += txt(labw + bw + 8, y + 16, note, 10.5, 'var(--ink2)', 'start', mono=True)
    return svg(pid, w, 20 + len(rows) * 34, b)


# ------------------------------------------------------------ violations graph
def viol_graph(lang):
    p = f'vg-{lang}'
    b = ''
    nodes = {'SKILL.md': (310, 20), 'interview.md': (40, 130), 'report-shell.html': (310, 250), 'design-system.md': (580, 130),
             'owasp-checklist.md': (580, 250), 'evidence-map.md': (40, 250), 'plugin.json': (580, 20)}
    for nm, (xx, yy) in nodes.items():
        b += box(xx, yy, 190, 40, nm)
    def edge(a, c, label, lx, ly, col='b'):
        (x1, y1), (x2, y2) = nodes[a], nodes[c]
        nonlocal b
        b += line(p, x1 + 95, y1 + (40 if y2 > y1 else 0), x2 + 95, y2 + (0 if y2 > y1 else 40), col, cls='draw')
        b += txt(lx, ly, label, 10.5, COL[col], 'start', 600)
    edge('SKILL.md', 'interview.md', 'V-01 · 5–8 / 8–12 / 6–20', 96, 94)
    edge('SKILL.md', 'report-shell.html', 'V-02 · V-04', 414, 160)
    edge('design-system.md', 'report-shell.html', 'V-03 · 4.5:1', 560, 216)
    edge('SKILL.md', 'owasp-checklist.md', 'V-05 · 2021', 598, 110, 'w')
    edge('SKILL.md', 'evidence-map.md', 'V-08', 150, 216, 'w')
    b += f'<line x1="500" y1="40" x2="576" y2="40" stroke="var(--bad)" stroke-width="1.5" stroke-dasharray="4,3" marker-end="url(#{p}-b)"/>'
    b += txt(538, 32, 'V-07', 10.5, 'var(--bad)', weight=600)
    b += txt(405, 308, 'V-09 · ' + L(lang, 'self-check regex', 'regex del self-check'), 10.5, 'var(--warn)', weight=600)
    b += txt(40, 60, 'V-06 · baseline-diff.md, state-schema.md', 10.5, 'var(--warn)', 'start', 600)
    b += txt(40, 76, L(lang, '(not drawn: a leak, not an edge)', '(sin dibujar: es una fuga, no una arista)'), 10.5, 'var(--ink3)', 'start')
    return svg(p, 800, 320, b)


# ------------------------------------------------------------ owasp strip
def owasp_strip(lang, cats):
    p = f'ow-{lang}'
    b = ''
    col = {'ok': 'var(--ok)', 'warn': 'var(--warn)', 'bad': 'var(--bad)', 'na': 'var(--na)'}
    lab = {'ok': ('Pass', 'Pasa'), 'warn': ('At risk', 'En riesgo'), 'bad': ('Fail', 'Falla'), 'na': ('N/A', 'N/A')}
    for n, (cid, st) in enumerate(cats):
        xx = 8 + n * 79
        b += f'<rect x="{xx}" y="10" width="72" height="50" rx="5" fill="{col[st]}" opacity=".22"/>'
        b += f'<rect x="{xx}" y="10" width="72" height="5" rx="2" fill="{col[st]}"/>'
        b += txt(xx + 36, 36, cid, 12, 'var(--ink)', weight=600)
        b += txt(xx + 36, 52, L(lang, *lab[st]), 10.5, 'var(--ink2)')
    return svg(p, 800, 70, b)


# ------------------------------------------------------------ file timeline
def timeline(lang):
    p = f'tl-{lang}'
    b = line(p, 40, 70, 770, 70, 'm', w=1.5)
    pts = [(110, '2026-08-14', 'repo-command-center copy.zip', L(lang, '15 files · 124,270 B', '15 archivos · 124,270 B')),
           (300, '2026-08-31', '~/.claude/skills/…/SKILL.md', L(lang, 'installed copy · last change', 'copia instalada · último cambio')),
           (670, '2026-11-29', 'repo-command-center-v1/', L(lang, 'packaged as plugin · 152,938 B', 'empaquetado como plugin · 152,938 B'))]
    for xx, d, a, s in pts:
        b += f'<circle cx="{xx}" cy="70" r="6" fill="var(--accent)"/>'
        b += txt(xx, 50, d, 11.5, 'var(--ink)', weight=600, mono=True)
        b += txt(xx, 96, a, 10.5, 'var(--ink2)', mono=True)
        b += txt(xx, 112, s, 10.5, 'var(--ink3)')
    b += txt(485, 62, L(lang, 'no recorded change · heavy use (your answer)', 'sin cambios registrados · uso intenso (tu respuesta)'), 10.5, 'var(--ink3)')
    return svg(p, 800, 126, b)


# ------------------------------------------------------------ pathways
def pathways(lang, tot):
    p = f'pw-{lang}'
    b = ''
    b += txt(40, 22, L(lang, 'effort hours →', 'horas de esfuerzo →'), 10.5, 'var(--ink3)', 'start')
    sc = 22  # px per hour
    x0 = 150
    for hh in (0, 5, 10, 15, 20):
        xx = x0 + hh * sc
        b += f'<line x1="{xx}" y1="30" x2="{xx}" y2="262" stroke="var(--line)" stroke-dasharray="2,4"/>'
        b += txt(xx, 276, f'{hh}h', 10.5, 'var(--ink3)')
    b += box(14, 120, 110, 44, L(lang, 'Shared start', 'Inicio común'), 'P-01 · P-03', stroke='var(--accent)')
    tracks = [
        ('B', L(lang, 'Tidy and freeze', 'Ordenar y congelar'), 60, 'o', [('P-04', 1), ('P-02', 1), ('P-06', .25), ('P-09', .25)]),
        ('A', L(lang, 'Cut the bill', 'Bajar la cuenta'), 142, 'a', [('P-11', 4), ('P-04', 1), ('P-10', 16)]),
        ('C', L(lang, 'Team-ready', 'Lista para equipo'), 224, 'w', [('P-04', 1), ('P-02', 1), ('P-06', .25), ('P-09', .25), ('P-07', 1), ('P-08', 1), ('P-05', 4), ('P-12', 4)]),
    ]
    for key, name, y, c, items in tracks:
        b += path(p, f'M124,142 C140,142 136,{y} {x0 + 2 * sc - 4},{y}', c)
        cur = 2.0
        for pid_, hh in items:
            w = max(hh * sc - 3, 14)
            xx = x0 + cur * sc
            b += f'<rect class="grow" x="{xx}" y="{y - 12}" width="{w}" height="24" rx="4" fill="{COL[c]}" opacity=".8"/>'
            if hh >= 4:
                b += txt(xx + w / 2, y + 4, pid_, 10.5, 'var(--bg)', weight=700)
            cur += hh
        b += txt(x0 + cur * sc + 8, y + 4, f'{key} · {name} · {tot[key]:g}h', 11, 'var(--ink)', 'start', 600)
    b += txt(x0 + 2 * sc, 44, L(lang, '◆ divergence after 2h', '◆ divergencia tras 2h'), 10.5, 'var(--ink2)', 'start')
    return svg(p, 880, 286, b)


# ------------------------------------------------------------ burn-down
def burndown(lang, steps, total):
    p = f'bd-{lang}'
    x0, y0, w, h = 40, 24, 720, 216
    maxh = steps[-1][1]
    b = f'<line x1="{x0}" y1="{y0 + h}" x2="{x0 + w}" y2="{y0 + h}" stroke="var(--line)"/><line x1="{x0}" y1="{y0}" x2="{x0}" y2="{y0 + h}" stroke="var(--line)"/>'
    for g in (0, 4, 8, 12, 16):
        yy = y0 + h - h * g / total
        b += txt(x0 - 8, yy + 4, str(g), 10.5, 'var(--ink3)', 'end')
        b += f'<line x1="{x0}" y1="{yy}" x2="{x0 + w}" y2="{yy}" stroke="var(--line)" stroke-dasharray="2,5"/>'
    for hh in (0, 5, 10, 15, 20, 25, 30):
        xx = x0 + w * hh / maxh
        b += txt(xx, y0 + h + 16, f'{hh}h', 10.5, 'var(--ink3)')
    d = f'M{x0},{y0}'
    px, rem = x0, total
    for pid_, cum, left in steps:
        xx = x0 + w * cum / maxh
        yy = y0 + h - h * left / total
        d += f' L{xx:.1f},{y0 + h - h * rem / total:.1f} L{xx:.1f},{yy:.1f}'
        rem = left
        b += f'<circle cx="{xx:.1f}" cy="{yy:.1f}" r="3.5" fill="var(--accent)"/>'
    b += f'<path class="draw" d="{d}" fill="none" stroke="var(--accent)" stroke-width="2"/>'
    xm = x0 + w * 4.5 / maxh
    b += f'<line x1="{xm}" y1="{y0}" x2="{xm}" y2="{y0 + h}" stroke="var(--ok)" stroke-dasharray="4,3"/>'
    b += txt(xm + 8, y0 + 14, L(lang, '4.5h · 10 of 16 closed (phase Now)', '4.5h · 10 de 16 cerradas (fase Now)'), 10.5, 'var(--ok)', 'start', 600)
    b += txt(x0 + w * 14.5 / maxh + 6, y0 + h - h * 2 / total - 8, 'P-11', 10.5, 'var(--ink2)', 'start')
    b += txt(x0 + w * 18.5 / maxh + 6, y0 + h - h * 1 / total - 8, 'P-12', 10.5, 'var(--ink2)', 'start')
    b += txt(x0 + w - 6, y0 + h - 30, L(lang, 'P-10 · 16h closes the last gap', 'P-10 · 16h cierra la última brecha'), 10.5, 'var(--ink2)', 'end')
    b += txt(x0 + 6, y0 - 6, L(lang, 'gaps open ↓', 'brechas abiertas ↓'), 10.5, 'var(--ink3)', 'start')
    return svg(p, 780, 262, b)


# ------------------------------------------------------------ docs orientation
def orientation(lang):
    p = f'or-{lang}'
    items = [('SKILL.md', L(lang, 'the whole procedure, Steps 0–4', 'todo el procedimiento, Pasos 0–4')),
             ('references/tab-depth.md', L(lang, 'what "complete" means per tab', 'qué significa "completo" por tab')),
             ('references/state-schema.md', L(lang, 'the record every run reads and writes', 'el registro que cada corrida lee y escribe')),
             ('references/baseline-diff.md', L(lang, 'baseline vs delta, ID permanence', 'baseline vs delta, permanencia de IDs')),
             ('references/prompt-library.md', L(lang, 'prompt anatomy and effort bands', 'anatomía del prompt y bandas de esfuerzo')),
             ('assets/report-shell.html', L(lang, 'template, classes, runtime self-check', 'plantilla, clases, self-check en runtime')),
             ('INSTALL.md', L(lang, 'where to place it, per surface', 'dónde colocarla, por superficie'))]
    b = ''
    for n, (f, d) in enumerate(items):
        col, row = n % 4, n // 4
        xx, yy = 12 + col * 198, 14 + row * 92
        b += f'<rect x="{xx}" y="{yy}" width="182" height="70" rx="6" fill="var(--panel2)" stroke="var(--line)"/>'
        b += f'<circle cx="{xx + 18}" cy="{yy + 20}" r="10" fill="var(--accent)"/>' + txt(xx + 18, yy + 24, str(n + 1), 11, 'var(--bg)', weight=700)
        b += txt(xx + 34, yy + 24, f.split('/')[-1], 11, 'var(--ink)', 'start', 600, mono=True)
        words, lines_, cur = d.split(), [], ''
        for wd in words:
            if len(cur) + len(wd) > 27:
                lines_.append(cur); cur = wd
            else:
                cur = (cur + ' ' + wd).strip()
        lines_.append(cur)
        for k, ln in enumerate(lines_[:2]):
            b += txt(xx + 12, yy + 44 + k * 14, ln, 10.5, 'var(--ink2)', 'start')
        if n < len(items) - 1 and col < 3:
            b += line(p, xx + 182, yy + 35, xx + 196, yy + 35, 'm', w=1)
    return svg(p, 804, 190, b)


# ------------------------------------------------------------ gantt
def gantt(lang):
    p = f'gn-{lang}'
    order = ['P-01', 'P-02', 'P-03', 'P-04', 'P-06', 'P-09', 'P-07', 'P-08', 'P-05', 'P-11', 'P-12', 'P-10']
    x0, colw = 250, 180
    b = ''
    for n, ph in enumerate(['Now', 'Next', 'Later']):
        b += f'<rect x="{x0 + n * colw}" y="8" width="{colw - 6}" height="{40 + len(order) * 28}" rx="5" fill="var(--panel)" stroke="var(--line)"/>'
        b += txt(x0 + n * colw + colw / 2 - 3, 26, ph, 11, 'var(--ink3)', weight=600, mono=True)
    pos = {}
    off = {'now': 0, 'next': 0, 'later': 0}
    phx = {'now': 0, 'next': 1, 'later': 2}
    colr = {'now': 'a', 'next': 'w', 'later': 'm'}
    for n, pid_ in enumerate(order):
        pr = PMAP[pid_]
        ph = pr[9]
        y = 40 + n * 28
        hh = PH[pid_]
        w = {0.25: 26, 1: 46, 4: 86, 16: 150}[hh]
        slot = {'now': [10, 70, 70, 70, 70, 70], 'next': [14, 14, 14, 14], 'later': [14, 14]}[ph][off[ph]]
        off[ph] += 1
        xx = x0 + phx[ph] * colw + slot
        pos[pid_] = (xx, y, w)
        b += txt(x0 - 10, y + 15, f'{pid_} · ' + (pr[6] if lang == 'en' else pr[7])[:34] + ('…' if len(pr[6] if lang == 'en' else pr[7]) > 34 else ''), 10.5, 'var(--ink2)', 'end')
        b += f'<rect class="grow" data-i="{n % 8}" x="{xx}" y="{y}" width="{w}" height="20" rx="4" fill="{COL[colr[ph]]}" opacity=".85"/>'
        b += txt(xx + w + 5, y + 14, pr[3], 10.5, 'var(--ink3)', 'start', mono=True)
    for pid_ in order:
        for dep in PMAP[pid_][4]:
            (ax, ay, aw), (bx, by, _) = pos[dep], pos[pid_]
            sx, sy = ax + aw / 2, ay + 20
            b += f'<path d="M{sx},{sy} V{by + 10} H{bx - 3}" fill="none" stroke="var(--ink3)" stroke-width="1" stroke-dasharray="3,3" marker-end="url(#{p}-m)"/>'
    return svg(p, 880, 60 + len(order) * 28, b)


# ------------------------------------------------------------ distribution matrix
def matrix(lang, models, crit, scores):
    p = f'mx-{lang}'
    x0, cw, rh = 230, 138, 34
    b = ''
    for j, m in enumerate(models):
        b += txt(x0 + j * cw + cw / 2, 22, L(lang, *m), 11, 'var(--ink)', weight=600)
    for i, c in enumerate(crit):
        y = 34 + i * rh
        b += txt(x0 - 10, y + 21, L(lang, *c), 11, 'var(--ink2)', 'end')
        for j in range(len(models)):
            v = scores[j][i]
            b += f'<rect class="pop" x="{x0 + j * cw + 4}" y="{y + 3}" width="{cw - 8}" height="{rh - 6}" rx="4" fill="var(--accent)" fill-opacity="{0.08 + v * 0.14:.2f}" stroke="var(--line)"/>'
            b += txt(x0 + j * cw + cw / 2, y + 21, str(v), 12, 'var(--ink)', weight=600)
    y = 34 + len(crit) * rh + 6
    b += txt(x0 - 10, y + 18, L(lang, 'Total (unweighted, of 30)', 'Total (sin ponderar, de 30)'), 11, 'var(--ink)', 'end', 600)
    best = max(sum(s) for s in scores)
    for j in range(len(models)):
        tot = sum(scores[j])
        b += f'<rect x="{x0 + j * cw + 4}" y="{y}" width="{cw - 8}" height="28" rx="4" fill="none" stroke="{"var(--ok)" if tot == best else "var(--line)"}" stroke-width="{2 if tot == best else 1}"/>'
        b += txt(x0 + j * cw + cw / 2, y + 19, str(tot), 13, 'var(--ok)' if tot == best else 'var(--ink)', weight=700)
    return svg(p, x0 + len(models) * cw + 10, y + 40, b)
