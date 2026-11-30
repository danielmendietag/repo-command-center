"""Assemble HTML from the shell, the Markdown mirror, prompt files and rcc-state.json."""
import json, os, re, sys, glob
sys.path.insert(0, os.path.dirname(__file__))
import core
from core import *
from prompts import BRIEFING, BODY
import tabs as TB

HERE = os.path.dirname(os.path.abspath(__file__))
shell = open(os.path.join(S, 'assets/report-shell.html'), encoding='utf-8').read()
head = shell[:shell.index('<div class="app">')]
tail = shell[shell.index('<script>\n(function(){'):]
head = head.replace('{{REPO_NAME}}', REPO)
PAL = [('--ink:#e6edf3; --ink2:#9aa7b4; --ink3:#6e7b8a;', '--ink:#e6edf3; --ink2:#9aa7b4; --ink3:#8b98a6;'),
       ('--ok:#3fb950; --warn:#d29922; --bad:#f85149; --na:#6e7b8a;', '--ok:#3fb950; --warn:#d29922; --bad:#f85149; --na:#8b98a6;'),
       ('--ink:#1c2128; --ink2:#4a545e; --ink3:#6d7681;', '--ink:#1c2128; --ink2:#4a545e; --ink3:#5a636e;'),
       ('--ok:#1a7f37; --warn:#9a6700; --bad:#cf222e; --na:#6d7681;', '--ok:#187533; --warn:#8a5d00; --bad:#cf222e; --na:#5a636e;')]
for a, b in PAL:
    assert a in head, a
    head = head.replace(a, b)
shell_fixed = len(head.encode()) + len(tail.encode())

RAIL = [('arch', '01', 'Architecture', 'Arquitectura'), ('stack', '02', 'Tech Stack', 'Stack técnico'), ('viol', '03', 'Violations', 'Violaciones'),
        ('ready', '04', 'Readiness', 'Preparación'), ('owasp', '05', 'OWASP', 'OWASP'), ('deliv', '06', 'Deliverables', 'Entregables'),
        ('paths', '08', 'Pathways', 'Rutas'), ('target', '09', '100% Target', 'Meta 100%'), ('docs', '10', 'Usage & Docs', 'Uso y documentación'),
        ('road', '11', 'Roadmap', 'Hoja de ruta'), ('dist', '12', 'Distribution', 'Distribución'), ('brief', '14', 'Repo Briefing', 'Briefing del repo')]

PURPOSE = ('A Claude Code skill, packaged as a plugin, that audits a repository and writes a tabbed HTML command-center report plus a JSON state file, a Markdown mirror and one file per implementation prompt. '
           'It is prompt-only: 15 files, about 3,100 lines of Markdown and one HTML template, no executable code. This report is the skill auditing its own package. '
           'It is stable and in heavy personal use; the open questions are what a run costs, and what would have to be true before anyone else used it.',
           'Una skill de Claude Code, empaquetada como plugin, que audita un repositorio y escribe un reporte HTML tipo centro de mando con tabs, más un archivo de estado JSON, un espejo en Markdown y un archivo por cada prompt de implementación. '
           'Es de solo prompts: 15 archivos, unas 3,100 líneas de Markdown y una plantilla HTML, sin código ejecutable. Este reporte es la skill auditando su propio paquete. '
           'Es estable y tiene uso personal intenso; las preguntas abiertas son cuánto cuesta una corrida, y qué tendría que cumplirse antes de que alguien más la use.')

LIMITS = [
    ('<b>History.</b> The folder is not a git repository. How the skill changed, and whether it is really unchanged since late August, rests on file dates and your account.',
     '<b>Historial.</b> La carpeta no es un repositorio git. Cómo cambió la skill, y si de verdad no ha cambiado desde finales de agosto, descansa en fechas de archivo y en tu relato.'),
    ('<b>Real runs.</b> I read none of the reports this skill produced for other repos and saw no usage data. Reliability, trigger accuracy and cost per run on real targets are not measured here.',
     '<b>Corridas reales.</b> No leí ninguno de los reportes que esta skill produjo para otros repos ni vi datos de uso. La confiabilidad, la precisión del disparo y el costo por corrida en objetivos reales no se miden aquí.'),
    ('<b>Tokens.</b> Cost figures are byte counts from this one run, converted at four bytes per token. No billing or API usage was available.',
     '<b>Tokens.</b> Las cifras de costo son conteos de bytes de esta única corrida, convertidos a cuatro bytes por token. No hubo datos de facturación ni de uso de API.'),
    ('<b>The delta path.</b> This is the first report, so the delta flow — including the execution of stored verify commands — was traced from the instructions and not run.',
     '<b>La ruta delta.</b> Este es el primer reporte, así que el flujo delta — incluida la ejecución de comandos verify guardados — se trazó desde las instrucciones y no se ejecutó.'),
    ('<b>Other surfaces.</b> Behaviour in Cowork, claude.ai or as an installed plugin was not exercised. INSTALL.md\'s statements about them, and whether a harness reads plugin.json\'s description for triggering, are unverified.',
     '<b>Otras superficies.</b> No se ejercitó el comportamiento en Cowork, claude.ai ni como plugin instalado. Las afirmaciones de INSTALL.md sobre ellas, y si un harness lee la descripción de plugin.json para el disparo, están sin verificar.'),
    ('<b>OWASP 2025.</b> Publication and category changes were confirmed from secondary sources on 2026-11-29; the formal final date was not confirmed against OWASP\'s own notes.',
     '<b>OWASP 2025.</b> La publicación y los cambios de categorías se confirmaron con fuentes secundarias el 2026-11-29; la fecha formal de la versión final no se confirmó contra las notas de OWASP.'),
    ('<b>Harness settings.</b> What Bash is permitted to do when the skill runs is decided by your permission mode and settings, which were not read.',
     '<b>Configuración del harness.</b> Lo que Bash puede hacer cuando corre la skill lo deciden tu modo de permisos y tus settings, que no se leyeron.'),
]


def prompt_html(pid):
    p = PMAP[pid]
    deps = ', '.join(p[4]) or t('none', 'ninguna')
    k, sen, ses = SEV[p[2]]
    ev = xs(p[8])
    return (f'<details class="prompt" id="{pid}"><summary><span class="prompt-id">{pid}</span>'
            f'<span class="prompt-ttl">{t(p[6], p[7])}</span>'
            f'<span class="prompt-meta">{t(sen, ses)} · {p[3]} · {t("depends", "depende de")} {deps}</span>{prov(p[5])}'
            f'<button class="copy" type="button">Copy</button></summary>'
            f'<div class="prompt-body"><pre><code>{safe(BODY[pid])}</code></pre>'
            f'<p class="actions-note">{t("Evidence", "Evidencia")}: {ev}</p></div></details>')


def actions(tab):
    ids = tab['prompts']
    if not ids:
        return ''
    return (f'<div class="actions-h">{t("Addressing this", "Cómo abordarlo")} — {len(ids)} {t("prompts" if len(ids) > 1 else "prompt", "prompts" if len(ids) > 1 else "prompt")}</div>'
            + bi(f'<p class="actions-note">{tab["note"][0]}</p>', f'<p class="actions-note">{tab["note"][1]}</p>')
            + f'<p class="briefing-ref">{t("Each assumes the Repo Briefing has been pasted first. Prompt bodies are in English.", "Cada uno asume que el Briefing del repo se pegó primero. Los cuerpos de los prompts están en inglés.")}</p>'
            + ''.join(prompt_html(i) for i in ids))


def state_obj(V):
    def vblock(cmd, exp, res):
        return {'cmd': cmd, 'expectResolved': exp, 'lastResult': res, 'lastChecked': DATE}
    findings = [{'id': f[0], 'title': f[4], 'tab': f[1], 'severity': f[2], 'confidence': f[3], 'firstSeen': DATE, 'status': 'open', 'runsOpen': 1,
                 'locations': f[6], 'verify': vblock(f[7], f[8], V[f[0]]), 'prompts': f[9]} for f in FINDINGS]
    gaps = [{'id': g[0], 'title': g[3], 'severity': g[1], 'confidence': g[2], 'implies': g[5], 'status': 'open', 'firstSeen': DATE, 'runsOpen': 1,
             'verify': vblock(g[6], g[7], V[g[0]]), 'prompts': g[8]} for g in GAPS]
    allv = {f[0]: (f[7], f[8]) for f in FINDINGS}
    allv.update({g[0]: (g[6], g[7]) for g in GAPS})
    prompts = [{'id': p[0], 'title': p[6], 'tab': p[1], 'severity': p[2], 'effort': p[3], 'dependsOn': p[4], 'source': {'obs': 'observed', 'inf': 'inferred', 'usr': 'from user'}[p[5]],
                'phase': p[9], 'firstSeen': DATE, 'status': 'open', 'runsOpen': 1, 'findings': p[8],
                'verify': vblock(*allv[p[8][0]], V[p[8][0]])} for p in PROMPTS]
    return {
        'schema': 1, 'repo': REPO,
        'runs': [{'date': DATE, 'commit': None, 'baseline': True, 'readiness': TB.READINESS, 'criticals': 0, 'violations': 9, 'coverage': 'n/a',
                  'owasp': {'fail': TB.OW_COUNT['bad'], 'risk': TB.OW_COUNT['warn'], 'pass': TB.OW_COUNT['ok'], 'na': TB.OW_COUNT['na']}, 'owaspEdition': '2021'}],
        'context': {'lifecycle': 'stable personal tool, unpublished, heavy local use', 'capacity': 'solo; hours per week not stated (4h/week assumed for calendar conversion)',
                    'horizon': 'no dates', 'audience': 'self', 'tracker': 'none', 'asked': DATE,
                    'answers': {'distribution': 'personal only; possibly committed to a repo in future', 'surfaces': 'local harness only',
                                'release_bar': 'manifest complete; reliable NL trigger; eval set >=3 repos passes self-check; no project residue; README + version',
                                'evaluated': 'used a lot; nothing recorded', 'known_issues': 'tokens spent per report', 'canonical': 'this folder',
                                'reports_location': 'outside the package (../reports relative to the package root)',
                                'verify_cwd': 'run verify commands from the package root, repo-command-center-v1/'},
                    'openQuestions': ['hours per week available', 'is the Spanish side read', 'is the Markdown mirror used when not committed',
                                      'decision D-1 renderer', 'decision D-2 default outputs', 'decision D-3 OWASP IDs', 'decision D-4 installed copy', 'which three repos are fixtures', 'license']},
        'findings': findings, 'prompts': prompts, 'retiredIds': [], 'structuralGaps': gaps,
    }


def build(sizes):
    core.es_bytes[0] = 0
    V = run_verifies()
    for f in FINDINGS:
        r, exp = V[f[0]], f[8]
        ok_open = (r != exp) if exp not in ('non-empty',) else (r == '')
        assert ok_open, ('verify does not reproduce', f[0], r)
    for g in GAPS:
        r, exp = V[g[0]], g[7]
        assert (r == '') if exp == 'non-empty' else (r != exp), ('gap verify', g[0], r)
    ctx = {'verify': V, 'sizes': sizes}
    T = TB.build(ctx)
    st = state_obj(V)

    # ---- briefing tab
    idx_rows = [[x(p[1], p[0]), (p[6], p[7]), f'<a class="xref" href="#{p[1]}">{dict((r[0], r[2]) for r in RAIL)[p[1]]}</a>', pill(SEV[p[2]][0], SEV[p[2]][1], SEV[p[2]][2]), p[3],
                 ', '.join(p[4]) or '—', xs(p[8]), pill('warn', 'open', 'abierto')] for p in PROMPTS]
    idx = Table([('ID', 'ID'), ('Title', 'Título'), ('Tab', 'Tab'), ('Severity', 'Severidad'), ('Effort', 'Esfuerzo'), ('Depends on', 'Depende de'), ('Closes', 'Cierra'), ('Status', 'Estado')], idx_rows)
    pdir = f'reports/{REPO}-prompts/'
    T['brief'] = dict(title=('Repo Briefing', 'Briefing del repositorio'), blocks=[
        P('The shared context every prompt assumes. Paste it once at the start of a working session, then paste individual prompts. These are drafts for you to choose from, not a queue to run unattended.',
          'El contexto compartido que asume cada prompt. Pégalo una vez al inicio de la sesión y luego pega los prompts individuales. Son borradores para que elijas, no una cola para ejecutar sin supervisión.', 'sub'),
        Html(f'<details class="prompt" open><summary><span class="prompt-ttl">{t("Repo briefing — paste first", "Briefing — pegar primero")}</span>'
             f'<button class="copy" type="button">Copy</button></summary><div class="prompt-body"><pre><code>{safe(BRIEFING)}</code></pre></div></details>',
             '````\n' + BRIEFING + '````\n'),
        H3('Prompt index — dependency order', 'Índice de prompts — orden de dependencia'), idx,
        P('IDs are permanent from this run on. Highest issued: V-09, F-A08, G-04, P-12. No ID has been retired.',
          'Los IDs son permanentes a partir de esta corrida. Más altos emitidos: V-09, F-A08, G-04, P-12. Ningún ID se ha retirado.'),
        H3('Files', 'Archivos'),
        Html(f'<p class="actions-note">{t("Also written, with the briefing inlined, to", "También escritos, con el briefing incluido, en")} <code>{pdir}</code> · '
             f'{t("canonical record", "registro canónico")}: <code>reports/rcc-state.json</code></p>', f'Prompt files: `{pdir}` · canonical record: `reports/rcc-state.json`\n'),
    ], prompts=[], note=None)

    # ---- HTML
    rail = ''.join(
        f'<button class="tab" role="tab" aria-selected="{"true" if i == 0 else "false"}" data-tab="{tid}"><span class="num">{num}</span>{t(en, es)}'
        + ('<span class="flag warn">9</span>' if tid == 'viol' else '') + (f'<span class="flag warn">{TB.OW_COUNT["warn"]}</span>' if tid == 'owasp' else '') + '</button>'
        for i, (tid, num, en, es) in enumerate(RAIL))
    embedded = {'generated': DATE, 'commit': None, 'baseline': True, **{k: st['runs'][0][k] for k in ('readiness', 'criticals', 'violations', 'coverage', 'owasp', 'owaspEdition')},
                'prompts': [{'id': p['id'], 'title': p['title'], 'severity': p['severity'], 'status': p['status']} for p in st['prompts']],
                'ledger': [{'id': i['id'], 'title': i['title'], 'firstSeen': DATE, 'status': 'open', 'tab': HOME[i['id']]} for i in st['findings'] + st['structuralGaps'] + st['prompts']]}
    h = head + '<div class="app">\n<nav class="rail" role="tablist" aria-label="Report sections">'
    h += f'<div class="rail-brand"><div class="nm">{REPO}</div><div class="sb">{t("Claude Code skill", "Skill de Claude Code")} · {DATE}</div></div>{rail}<div class="rail-sp"></div>'
    h += ('<div class="toggles"><button class="tg" id="theme-tg" type="button" aria-label="Toggle theme">◐ <span id="theme-lbl">Light</span></button>'
          '<button class="tg" id="lang-tg" type="button" aria-label="Cambiar idioma">⇄ <span id="lang-lbl">ES</span></button></div></nav>\n<div class="main">\n<header>')
    h += f'<div class="eyebrow">{t("Repository Command Center", "Centro de mando del repositorio")}</div><h1>{REPO}</h1>'
    h += (f'<div class="meta">{t("Claude Code skill (plugin package)", "Skill de Claude Code (paquete de plugin)")} · Markdown + HTML · '
          f'{t("stable, personal, unpublished", "estable, personal, sin publicar")} · {DATE} · {t("not a git repository", "no es un repositorio git")} · '
          f'{t("baseline run — later runs diff against this one", "corrida baseline — las siguientes se comparan contra esta")}</div>')
    h += bi(f'<p class="purpose">{PURPOSE[0]}</p>', f'<p class="purpose">{PURPOSE[1]}</p>')
    h += '<div class="badges">'
    for k, v, c in [(('Readiness', 'Preparación'), f'{TB.READINESS}%', 'warn'), (('Critical', 'Críticos'), '0', 'ok'), (('Open PRs', 'PRs abiertos'), 'n/a', 'na'),
                    (('Coverage', 'Cobertura'), 'n/a', 'na'), (('Violations', 'Violaciones'), '9', 'warn'), (('Structural gaps', 'Brechas estructurales'), '4', 'bad')]:
        h += f'<div class="badge"><div class="k">{t(*k)}</div><div class="v {c}">{v}</div></div>'
    h += '</div>'
    h += (f'<div class="limits"><h4>{t("What this analysis could not see", "Lo que este análisis no pudo observar")}</h4>'
          + bi('<ul>' + ''.join(f'<li>{l[0]}</li>' for l in LIMITS) + '</ul>', '<ul>' + ''.join(f'<li>{l[1]}</li>' for l in LIMITS) + '</ul>') + '</div></header>\n')
    h += '<script type="application/json" id="rcc-state">\n' + json.dumps(embedded, ensure_ascii=False).replace('</', '<\\/') + '\n</script>\n'
    for i, (tid, num, en, es) in enumerate(RAIL):
        tab = T[tid]
        h += f'<section role="tabpanel" id="{tid}"{" class=" + chr(34) + "active" + chr(34) if i == 0 else ""}>'
        h += f'<h2>{t(*tab["title"])}</h2>'
        if 'score' in tab:
            pct, lbl, rs = tab['score']
            h += (f'<div class="score"><span class="n">{pct}%</span><span class="lbl">{t(*lbl)}</span></div>'
                  f'<div class="bar"><span data-w="{pct}" style="width:{pct}%"></span></div>'
                  + bi(f'<div class="reasoning">{rs[0]}</div>', f'<div class="reasoning">{rs[1]}</div>'))
        h += ''.join(b.html() for b in tab['blocks']) + actions(tab) + '</section>\n'
    h += (f'<footer><span>{REPO} · {t("no commit: not a git repository", "sin commit: no es un repositorio git")} · {DATE}</span>'
          f'<span>{t("Palette: the shell defaults — the target has no design system other than its own template. --ink3/--na (both themes) and light --ok/--warn were darkened or lightened to clear 4.5:1 (V-03).", "Paleta: los valores por defecto del shell — el objetivo no tiene más sistema de diseño que su propia plantilla. --ink3/--na (ambos temas) y --ok/--warn del tema claro se ajustaron para superar 4.5:1 (V-03).")} · '
          f'{t("Bilingual except prompt bodies, the briefing and the Markdown mirror, which are English-only. Tabs 07 (Store) and 13 (Integrations) omitted: not mobile, no CI or PM tooling. OWASP edition: 2021.", "Bilingüe salvo los cuerpos de los prompts, el briefing y el espejo Markdown, que están solo en inglés. Se omiten los tabs 07 (Tienda) y 13 (Integraciones): no es móvil, no hay CI ni herramientas de PM. Edición de OWASP: 2021.")}</span></footer>\n</div>\n</div>\n')
    h += tail

    # ---- Markdown mirror
    m = (f'---\nrepo: {REPO}\ndate: {DATE}\ncommit: none (not a git repository)\nbaseline: true\nreadiness: {TB.READINESS}\ncriticals: 0\nviolations: 9\nstructural_gaps: 4\n'
         f'owasp: {{fail: {TB.OW_COUNT["bad"]}, at_risk: {TB.OW_COUNT["warn"]}, pass: {TB.OW_COUNT["ok"]}, not_assessable: {TB.OW_COUNT["na"]}}}\nowasp_edition: 2021\nprompts: 12\nlanguage: en (the HTML is bilingual)\n---\n\n'
         f'# {REPO} — Command Center\n\n{md_inline(PURPOSE[0])}\n\n**What this analysis could not see**\n\n' + '\n'.join('- ' + md_inline(l[0]) for l in LIMITS) + '\n\n')
    for tid, num, en, es in RAIL:
        tab = T[tid]
        m += f'## {num} · {tab["title"][0]}\n\n'
        if 'score' in tab:
            m += f'**{tab["score"][0]}% — {tab["score"][1][0]}**\n\n{md_inline(tab["score"][2][0])}\n\n'
        m += '\n'.join(b.md() for b in tab['blocks'] if b.md()) + '\n'
        if tab['prompts']:
            m += f'### Addressing this — {len(tab["prompts"])} prompt(s)\n\n{tab["note"][0]}\n\n'
            for pid in tab['prompts']:
                p = PMAP[pid]
                m += f'#### {pid} · {p[6]}\n\n**Severity** {p[2]} · **Effort** {p[3]} · **Depends on** {", ".join(p[4]) or "none"} · **Closes** {", ".join(p[8])} · full text: `{REPO}-prompts/`\n\n'
    m = re.sub(r'\n{3,}', '\n\n', m)

    # ---- prompt files
    pfiles = {}
    for p in PROMPTS:
        slug = re.sub(r'[^a-z0-9]+', '-', p[6].lower()).strip('-')[:48].strip('-')
        pfiles[f'{p[0]}-{slug}.md'] = (f'# {p[0]} · {p[6]}\n\n**Severity** {p[2]} · **Effort** {p[3]} · **Depends on** {", ".join(p[4]) or "none"} · '
                                       f'**Source** {st["prompts"][PROMPTS.index(p)]["source"]} · **Closes** {", ".join(p[8])}\n\n'
                                       f'Report: `{REPO}-command-center-{DATE}.html` · tab `{p[1]}`\n\n## Repo briefing\n\n```\n{BRIEFING}```\n\n## Prompt\n\n{BODY[p[0]]}\n')
    return h, m, pfiles, st


def selfcheck(h):
    errs = []
    body = h[h.index('<div class="app">'):h.index('<script>\n(function(){')]
    ids = re.findall(r'\sid="([^"]+)"', body)
    for i in set(ids):
        if ids.count(i) > 1:
            errs.append(f'duplicate id {i}')
    panels = set(re.findall(r'<section role="tabpanel" id="([^"]+)"', body))
    rail = set(re.findall(r'data-tab="([^"]+)"', body))
    if panels != rail:
        errs.append(f'rail/panel mismatch {panels ^ rail}')
    for href in set(re.findall(r'<a class="xref" href="#([^"]+)"', body)):
        tab, _, anchor = href.partition(':')
        if tab not in panels:
            errs.append(f'xref unknown tab {href}')
        elif anchor and anchor not in ids:
            errs.append(f'xref missing anchor {href}')
    for pid in re.findall(r'<details class="prompt" id="([^"]+)"><summary><span class="prompt-id">([^<]+)', body):
        if pid[0] != pid[1]:
            errs.append(f'prompt id mismatch {pid}')
    left = re.findall(r'\{\{[A-Z_0-9]+\}\}', body)
    if left:
        errs.append(f'placeholders {left[:3]}')
    if re.search(r'<t (?![^>]*data-en="[^"]+")(?![^>]*data-es)', body):
        errs.append('t without both attrs')
    en, es = len(re.findall(r'class="l en"', body)), len(re.findall(r'class="l es"', body))
    if en != es:
        errs.append(f'language blocks {en} en vs {es} es')
    # traceability: every finding and gap has a row anchor and a prompt; every prompt is in its home tab, the index, the roadmap
    for f in FINDINGS + GAPS:
        if f'id="{f[0]}"' not in body:
            errs.append(f'no anchor for {f[0]}')
    for p in PROMPTS:
        if body.count(f'href="#{p[1]}:{p[0]}"') < 3:
            errs.append(f'{p[0]} referenced fewer than 3 times')
    return errs


sizes = None
for _ in range(3):
    h, m, pfiles, st = build(sizes)
    gen = sum(os.path.getsize(f) for f in glob.glob(os.path.join(HERE, '*.py')))
    new = {'html': len(h.encode()), 'md': len(m.encode()), 'prompts': sum(len(v.encode()) for v in pfiles.values()),
           'json': len(json.dumps(st, indent=1, ensure_ascii=False).encode()), 'es': core.es_bytes[0], 'shell_fixed': shell_fixed,
           'briefing': len(BRIEFING.encode()), 'gen': gen,
           'svg_es': sum(len(x.encode()) for x in re.findall(r'<div class="l es"><svg.*?</svg></div>', h, flags=re.S))}
    if sizes and abs(new['html'] - sizes['html']) < 40:
        sizes = new
        break
    sizes = new

errs = selfcheck(h)
print('sizes', sizes)
print('svg figures', h.count('<figure'))
print('self-check errors', errs)
if errs:
    sys.exit(1)
os.makedirs(os.path.join(OUT, f'{REPO}-prompts'), exist_ok=True)
st['runs'][0]['outputBytes'] = {k: sizes[k] for k in ('html', 'md', 'prompts', 'json')}
open(os.path.join(OUT, 'rcc-state.json'), 'w', encoding='utf-8').write(json.dumps(st, indent=1, ensure_ascii=False) + '\n')
open(os.path.join(OUT, f'{REPO}-command-center-{DATE}.html'), 'w', encoding='utf-8').write(h)
open(os.path.join(OUT, f'{REPO}-command-center-{DATE}.md'), 'w', encoding='utf-8').write(m)
for name, body in pfiles.items():
    open(os.path.join(OUT, f'{REPO}-prompts', name), 'w', encoding='utf-8').write(body)
print('written to', OUT)
