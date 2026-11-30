"""Shared helpers and the canonical data (findings, prompts) for this run."""
import html, os, re, subprocess

ROOT = '/Users/danielmendieta/repos/personal/skills/repo-command-center-v1'
S = ROOT + '/skills/repo-command-center'
OUT = '/Users/danielmendieta/repos/personal/skills/reports'
DATE = '2026-11-29'
REPO = 'repo-command-center'
SREL = 'skills/repo-command-center/'

es_bytes = [0]


def e(s):
    return html.escape(str(s), quote=True)


def bi(en, es, tag='div'):
    es_bytes[0] += len(es.encode())
    return f'<{tag} class="l en">{en}</{tag}><{tag} class="l es">{es}</{tag}>'


def t(en, es):
    es_bytes[0] += len(es.encode())
    return f'<t data-en="{e(en)}" data-es="{e(es)}"></t>'


def x(tab, anchor):
    return f'<a class="xref" href="#{tab}:{anchor}">{anchor}</a>'


HOME = {}  # id -> tab, filled below


def X(i):
    return x(HOME[i], i)


def xs(ids):
    return ' · '.join(X(i) for i in ids)


def pill(kind, en, es=None):
    return f'<span class="pill {kind}">{t(en, es or en)}</span>'


def prov(kind):
    lab = {'obs': ('observed', 'observado'), 'inf': ('inferred', 'inferido'), 'usr': ('from you', 'tu respuesta')}[kind]
    return f'<span class="prov {kind}">{t(*lab)}</span>'


def conf(kind):
    lab = {'hi': ('high confidence', 'confianza alta'), 'med': ('medium confidence', 'confianza media'),
           'lo': ('low confidence', 'confianza baja')}[kind]
    return f'<span class="conf {kind}">{t(*lab)}</span>'


def safe(s):
    """Escape for HTML and break double-brace tokens so the shell's runtime
    placeholder check does not fire on quoted source text."""
    return e(s).replace('{{', '{<i></i>{')


def read(rel):
    p = rel if rel.startswith('/') else os.path.join(ROOT, rel)
    with open(p, encoding='utf-8') as f:
        return f.read().split('\n')


def find_line(rel, needle):
    for i, l in enumerate(read(rel), 1):
        if needle in l:
            return i
    raise SystemExit(f'needle not found: {rel}: {needle}')


class Snip:
    def __init__(self, rel, needle, before, after, tag, cap_en, cap_es, hl_needles=None):
        self.rel, self.tag, self.cap_en, self.cap_es = rel, tag, cap_en, cap_es
        n = find_line(rel, needle)
        self.a, self.b = max(1, n - before), n + after
        lines = read(rel)
        self.rows = [(i, lines[i - 1]) for i in range(self.a, min(self.b, len(lines)) + 1)]
        hn = hl_needles or [needle]
        self.hl = {i for i, l in self.rows if any(h in l for h in hn)}

    def html(self):
        rows = ''.join(
            f'<span class="row{" hl" if i in self.hl else ""}"><span class="ln">{i}</span>{safe(l)}</span>'
            for i, l in self.rows)
        return (f'<div class="code"><div class="code-hd"><span class="fname">{e(self.rel)}</span>'
                f'<span class="loc">L{self.a}–{self.rows[-1][0]}</span><span class="tagline">{e(self.tag)}</span>'
                f'<button class="copy" type="button">Copy</button></div><pre>{rows}</pre>'
                f'<div class="cap">{bi(self.cap_en, self.cap_es)}</div></div>')

    def md(self):
        body = '\n'.join(l for _, l in self.rows)
        return f'`{self.rel}` L{self.a}–{self.rows[-1][0]} · {self.tag}\n\n````\n{body}\n````\n\n_{md_inline(self.cap_en)}_\n'


class Raw:
    """A code block whose content is command output or an excerpt of one long line."""
    def __init__(self, title, loc, tag, text, cap_en, cap_es, hl=()):
        self.title, self.loc, self.tag, self.text, self.cap_en, self.cap_es, self.hl = title, loc, tag, text, cap_en, cap_es, hl

    def html(self):
        rows = ''.join(
            f'<span class="row{" hl" if any(h in l for h in self.hl) else ""}">{safe(l)}</span>'
            for l in self.text.rstrip('\n').split('\n'))
        return (f'<div class="code"><div class="code-hd"><span class="fname">{e(self.title)}</span>'
                f'<span class="loc">{e(self.loc)}</span><span class="tagline">{e(self.tag)}</span>'
                f'<button class="copy" type="button">Copy</button></div><pre>{rows}</pre>'
                f'<div class="cap">{bi(self.cap_en, self.cap_es)}</div></div>')

    def md(self):
        return f'`{self.title}` {self.loc} · {self.tag}\n\n````\n{self.text.rstrip()}\n````\n\n_{md_inline(self.cap_en)}_\n'


def sh(cmd, cwd=ROOT):
    r = subprocess.run(cmd, shell=True, cwd=cwd, capture_output=True, text=True)
    return (r.stdout + r.stderr).strip()


def md_inline(s):
    s = re.sub(r'<t data-en="([^"]*)" data-es="[^"]*"></t>', lambda m: html.unescape(m.group(1)), s)
    s = re.sub(r'<(span|div) class="l es">.*?</\1>', '', s, flags=re.S)
    s = re.sub(r'<code>(.*?)</code>', r'`\1`', s, flags=re.S)
    s = re.sub(r'</?(b|strong)>', '**', s)
    s = re.sub(r'<br\s*/?>', ' ', s)
    s = re.sub(r'<li>', '\n- ', s)
    s = re.sub(r'<[^>]+>', '', s)
    return html.unescape(s).strip()


def cell_html(c):
    return bi(c[0], c[1], 'span') if isinstance(c, tuple) else str(c)


def cell_md(c):
    return md_inline(c[0] if isinstance(c, tuple) else str(c)).replace('|', '\\|').replace('\n', ' ')


class Table:
    def __init__(self, heads, rows, ids=None):
        self.heads, self.rows, self.ids = heads, rows, ids or [None] * len(rows)

    def html(self):
        h = ''.join(f'<th>{t(*hd)}</th>' for hd in self.heads)
        b = ''.join(
            f'<tr{f" id={chr(34)}{i}{chr(34)}" if i else ""}>' + ''.join(f'<td>{cell_html(c)}</td>' for c in r) + '</tr>'
            for r, i in zip(self.rows, self.ids))
        return f'<table><thead><tr>{h}</tr></thead><tbody>{b}</tbody></table>'

    def md(self):
        out = '| ' + ' | '.join(hd[0] for hd in self.heads) + ' |\n|' + '---|' * len(self.heads) + '\n'
        for r in self.rows:
            out += '| ' + ' | '.join(cell_md(c) for c in r) + ' |\n'
        return out


class P:
    def __init__(self, en, es, cls=None):
        self.en, self.es, self.cls = en, es, cls

    def html(self):
        c = f' class="{self.cls}"' if self.cls else ''
        return bi(f'<p{c}>{self.en}</p>', f'<p{c}>{self.es}</p>')

    def md(self):
        return md_inline(self.en) + '\n'


class H3:
    def __init__(self, en, es):
        self.en, self.es = en, es

    def html(self):
        return f'<h3>{t(self.en, self.es)}</h3>'

    def md(self):
        return f'### {self.en}\n'


class Card:
    def __init__(self, en, es):
        self.en, self.es = en, es

    def html(self):
        return f'<div class="card">{bi(self.en, self.es)}</div>'

    def md(self):
        return md_inline(self.en) + '\n'


class Grid:
    def __init__(self, cards):
        self.cards = cards

    def html(self):
        return '<div class="grid">' + ''.join(c.html() for c in self.cards) + '</div>'

    def md(self):
        return '\n'.join(c.md() for c in self.cards)


class Fig:
    def __init__(self, fn, cap_en, cap_es, mermaid=None):
        self.fn, self.cap_en, self.cap_es, self.mermaid = fn, cap_en, cap_es, mermaid

    def html(self):
        return (f'<figure class="anim"><div class="l en">{self.fn("en")}</div><div class="l es">{self.fn("es")}</div>'
                f'<figcaption>{bi(self.cap_en, self.cap_es)}</figcaption></figure>')

    def md(self):
        m = f'\n```mermaid\n{self.mermaid.strip()}\n```\n' if self.mermaid else ''
        return f'**Figure.** {md_inline(self.cap_en)}\n{m}'


class Html:
    def __init__(self, h, md=''):
        self.h, self.m = h, md

    def html(self):
        return self.h

    def md(self):
        return self.m


# ---------------------------------------------------------------- data
SEV = {'high': ('bad', 'High', 'Alta'), 'medium': ('warn', 'Medium', 'Media'), 'low': ('na', 'Low', 'Baja')}
BAND_H = {'~15m': 0.25, '~1h': 1, '~half day': 4, '~multi-day': 16}
sk = SREL

FINDINGS = [
    # id, tab, severity, conf, effort, title_en, title_es, locations, verify cmd, expectResolved, prompts
    ('V-01', 'viol', 'medium', 'hi', 'Interview budget is stated three incompatible ways',
     'El presupuesto de preguntas de la entrevista se define de tres formas incompatibles',
     ['SKILL.md:152', 'SKILL.md:200', 'references/interview.md:29'],
     f"grep -c '5–8 maximum' {sk}SKILL.md", '0', ['P-03']),
    ('V-02', 'viol', 'low', 'hi', 'SKILL.md names a limitations placeholder the shell does not contain',
     'SKILL.md nombra un placeholder de limitaciones que el shell no contiene',
     ['SKILL.md:239', 'assets/report-shell.html:353'],
     f"grep -c 'LIMITATIONS_LIST' {sk}SKILL.md", '0', ['P-03']),
    ('V-03', 'viol', 'medium', 'hi', "Shell default palette fails the skill's own 4.5:1 contrast floor",
     'La paleta por defecto del shell no cumple el mínimo de contraste 4.5:1 que la propia skill exige',
     ['assets/report-shell.html:35', 'assets/report-shell.html:45', 'references/design-system.md:72'],
     f"grep -c -- '--ink3:#6e7b8a' {sk}assets/report-shell.html", '0', ['P-04']),
    ('V-04', 'viol', 'low', 'hi', 'Shell chrome is not fully translated, contrary to SKILL.md',
     'El chrome del shell no está totalmente traducido, contra lo que dice SKILL.md',
     ['assets/report-shell.html:500', 'assets/report-shell.html:389', 'assets/report-shell.html:578', 'SKILL.md:220'],
     f"grep -c '<div>Now</div>' {sk}assets/report-shell.html", '0', ['P-04']),
    ('V-05', 'viol', 'medium', 'med', 'OWASP edition is pinned to 2021 in three files; the 2025 edition is out',
     'La edición de OWASP está fijada en 2021 en tres archivos; la edición 2025 ya salió',
     ['references/owasp-checklist.md:3', 'SKILL.md:400', 'assets/report-shell.html:432'],
     f"grep -c 'Top 10 (2021)' {sk}assets/report-shell.html", '0', ['P-05']),
    ('V-06', 'viol', 'low', 'hi', 'A real project name survives in two distributable reference files',
     'El nombre de un proyecto real sobrevive en dos archivos de referencia distribuibles',
     ['references/baseline-diff.md:94', 'references/state-schema.md:42'],
     "grep -rli myteebox skills | wc -l | tr -d ' '", '0', ['P-06']),
    ('V-07', 'viol', 'medium', 'hi', 'plugin.json description is cut mid-word and the manifest has no version',
     'La descripción de plugin.json está cortada a media palabra y el manifiesto no tiene versión',
     ['.claude-plugin/plugin.json:1'],
     "jq -r '.description | endswith(\"project i\")' .claude-plugin/plugin.json", 'false', ['P-02']),
    ('V-08', 'viol', 'low', 'hi', 'Non-git targets are declared supported but the evidence map has no non-git fallback',
     'Se declaran soportados los directorios sin git, pero el mapa de evidencia no tiene alternativa sin git',
     ['SKILL.md:69', 'references/evidence-map.md:56'],
     f"grep -niE 'non-git|not a git|without git' {sk}references/evidence-map.md", 'non-empty', ['P-03']),
    ('V-09', 'viol', 'low', 'med', 'Runtime self-check flags any quoted double-brace token as an unfilled placeholder',
     'El self-check en runtime marca cualquier token citado entre llaves dobles como placeholder sin llenar',
     ['assets/report-shell.html:689'],
     f"grep -c 'document.body.innerHTML.match' {sk}assets/report-shell.html", '0', ['P-04']),
    ('F-A01', 'owasp', 'low', 'med', 'Unrestricted Bash and an unused WebFetch grant; read-only is a prose rule',
     'Bash sin restricción y un permiso de WebFetch sin uso; el solo-lectura es una regla en prosa',
     ['SKILL.md:16', 'INSTALL.md:77', 'references/evidence-map.md:40'],
     f"grep -c '^allowed-tools:.*WebFetch' {sk}SKILL.md", '0', ['P-09']),
    ('F-A03', 'owasp', 'medium', 'med', 'Repo-derived text reaches HTML and prompts with no escaping or untrusted-content rule',
     'El texto derivado del repo llega al HTML y a los prompts sin regla de escape ni de contenido no confiable',
     ['SKILL.md (absent)', 'references/tab-depth.md:53'],
     f"grep -rniE 'html-escape|untrusted' {sk}SKILL.md {sk}references", 'non-empty', ['P-07']),
    ('F-A08', 'owasp', 'medium', 'med', 'Delta runs execute verify commands read from a committed JSON file without validating them',
     'Las corridas delta ejecutan comandos verify leídos de un JSON versionado sin validarlos',
     ['SKILL.md:130', 'references/state-schema.md:98', 'references/baseline-diff.md:101'],
     f"grep -niE 'allowlist|allow-list' {sk}references/state-schema.md", 'non-empty', ['P-08']),
]

GAPS = [
    ('G-01', 'high', 'med', 'No scripts layer: every deterministic step is re-performed by the model',
     'No hay capa de scripts: cada paso determinista lo vuelve a ejecutar el modelo',
     'state-schema.md calls the JSON canonical and the HTML "a rendering"; output-formats.md defines six mechanical checks',
     f'ls {sk}scripts 2>/dev/null', 'non-empty', ['P-10']),
    ('G-02', 'medium', 'hi', 'No eval set or recorded runs, although the stated release bar requires three',
     'No hay set de evals ni corridas registradas, aunque la definición de release exige tres',
     'your release definition (interview Q6); diagrams.md:43 and baseline-diff.md:30 cite past failures that nothing now tests for',
     f'ls {sk}evals evals 2>/dev/null', 'non-empty', ['P-12']),
    ('G-03', 'high', 'med', 'The canonical source has no version control, version number or changelog',
     'La fuente canónica no tiene control de versiones, número de versión ni changelog',
     'two byte-identical copies plus an older zip; state-schema.md says "Earlier versions" with no way to name one',
     'git rev-parse --is-inside-work-tree 2>/dev/null', 'true', ['P-01']),
    ('G-04', 'high', 'med', 'No cost policy: one depth, two languages and four output forms on every run',
     'No hay política de costo: una sola profundidad, dos idiomas y cuatro formas de salida en cada corrida',
     'your only stated pain is tokens per report (interview Q8); the skill has no lean mode, language flag or budget',
     f"grep -niE -- '--lean|--lang' {sk}SKILL.md", 'non-empty', ['P-11']),
]

PROMPTS = [
    # id, tab, sev, effort, deps, source, title_en, title_es, findings, phase
    ('P-01', 'arch', 'high', '~1h', [], 'obs', 'Put the skill under git with a version and a changelog',
     'Poner la skill bajo git con versión y changelog', ['G-03'], 'now'),
    ('P-02', 'viol', 'medium', '~1h', ['P-01'], 'obs', 'Complete the plugin manifest and add README and LICENSE',
     'Completar el manifiesto del plugin y agregar README y LICENSE', ['V-07'], 'now'),
    ('P-03', 'viol', 'medium', '~1h', ['P-01'], 'obs', 'Reconcile the instruction contradictions (interview budget, placeholder name, non-git path)',
     'Reconciliar las contradicciones de instrucciones (presupuesto de entrevista, nombre del placeholder, ruta sin git)',
     ['V-01', 'V-02', 'V-08'], 'now'),
    ('P-04', 'viol', 'medium', '~1h', ['P-01'], 'obs', 'Fix the shell: passing default palette, translated chrome, scoped self-check',
     'Corregir el shell: paleta por defecto que cumpla, chrome traducido, self-check acotado', ['V-03', 'V-04', 'V-09'], 'now'),
    ('P-05', 'owasp', 'medium', '~half day', ['P-01'], 'obs', 'Move the OWASP checklist to the 2025 edition without breaking finding IDs',
     'Migrar el checklist OWASP a la edición 2025 sin romper los IDs de hallazgos', ['V-05'], 'next'),
    ('P-06', 'viol', 'low', '~15m', ['P-01'], 'obs', 'Replace project-specific examples with neutral ones',
     'Sustituir los ejemplos específicos de un proyecto por ejemplos neutros', ['V-06'], 'now'),
    ('P-07', 'owasp', 'medium', '~1h', ['P-01'], 'inf', 'Add an escaping rule and an untrusted-content rule',
     'Agregar una regla de escape y una regla de contenido no confiable', ['F-A03'], 'next'),
    ('P-08', 'owasp', 'medium', '~1h', ['P-01'], 'obs', 'Validate verify commands against an allowlist before executing them',
     'Validar los comandos verify contra una allowlist antes de ejecutarlos', ['F-A08'], 'next'),
    ('P-09', 'owasp', 'low', '~15m', ['P-01'], 'obs', 'Tighten allowed-tools to what the skill actually uses',
     'Reducir allowed-tools a lo que la skill realmente usa', ['F-A01'], 'now'),
    ('P-10', 'arch', 'high', '~multi-day', ['P-03', 'P-04'], 'inf', 'Add a scripts layer that renders HTML, Markdown and prompt files from rcc-state.json',
     'Agregar una capa de scripts que renderice HTML, Markdown y prompts desde rcc-state.json', ['G-01'], 'later'),
    ('P-11', 'stack', 'high', '~half day', ['P-03'], 'usr', 'Add a cost policy: lean mode, language flag, per-run size record',
     'Agregar una política de costo: modo lean, flag de idioma, registro de tamaño por corrida', ['G-04'], 'next'),
    ('P-12', 'ready', 'medium', '~half day', ['P-01'], 'usr', 'Create a three-repo eval set with mechanical pass criteria',
     'Crear un set de evals de tres repos con criterios mecánicos de aprobación', ['G-02'], 'later'),
]

for f in FINDINGS:
    HOME[f[0]] = f[1]
for g in GAPS:
    HOME[g[0]] = 'arch'
for p in PROMPTS:
    HOME[p[0]] = p[1]

PH = {p[0]: BAND_H[p[3]] for p in PROMPTS}
PMAP = {p[0]: p for p in PROMPTS}


def hours(ids):
    return sum(PH[i] for i in ids)


def fmt_h(h):
    return f'{h:g}h'


def run_verifies():
    res = {}
    for f in FINDINGS:
        res[f[0]] = sh(f[7])
    for g in GAPS:
        res[g[0]] = sh(g[6])
    return res
