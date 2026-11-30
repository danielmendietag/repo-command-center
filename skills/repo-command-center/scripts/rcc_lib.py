"""Shared helpers for the repo-command-center scripts. Python 3 standard library only.

Everything that originates in an audited repository is treated as untrusted text:
strings are HTML-escaped before the small inline markup is applied, snippets are read
from disk by path and line range, and stored verify commands pass an allowlist before
they are executed.
"""
import fnmatch
import html
import json
import os
import re
import shlex

SCHEMA = 2
BAND_HOURS = {'~15m': 0.25, '~1h': 1, '~half day': 4, '~multi-day': 16}
SEVERITY = {'critical': ('bad', 'Critical', 'Crítica'), 'high': ('bad', 'High', 'Alta'),
            'medium': ('warn', 'Medium', 'Media'), 'low': ('na', 'Low', 'Baja')}
SECRET_GLOBS = ('.env', '.env.*', '*.pem', '*.key', '*.pfx', '*.p12', '*.jks', '*.keystore',
                'id_rsa*', 'id_ed25519*', 'credentials*.json', '*.mobileprovision')
TAB_ORDER = [('arch', '01', 'Architecture', 'Arquitectura'), ('stack', '02', 'Tech Stack', 'Stack técnico'),
             ('viol', '03', 'Violations', 'Violaciones'), ('ready', '04', 'Readiness', 'Preparación'),
             ('owasp', '05', 'OWASP', 'OWASP'), ('deliv', '06', 'Deliverables', 'Entregables'),
             ('store', '07', 'Store Governance', 'Gobernanza de tienda'), ('paths', '08', 'Pathways', 'Rutas'),
             ('target', '09', '100% Target', 'Meta 100%'), ('docs', '10', 'Usage & Docs', 'Uso y documentación'),
             ('road', '11', 'Roadmap', 'Hoja de ruta'), ('dist', '12', 'Distribution', 'Distribución'),
             ('integ', '13', 'Integrations', 'Integraciones'), ('brief', '14', 'Repo Briefing', 'Briefing del repo')]


def load_json(path):
    with open(path, encoding='utf-8') as f:
        return json.load(f)


def dump_json(path, obj):
    tmp = path + '.tmp'
    with open(tmp, 'w', encoding='utf-8') as f:
        json.dump(obj, f, indent=1, ensure_ascii=False)
        f.write('\n')
    os.replace(tmp, path)


def esc(s):
    return html.escape(str(s), quote=True)


def is_secret_path(path):
    base = os.path.basename(path)
    return any(fnmatch.fnmatch(base, g) for g in SECRET_GLOBS)


# ----------------------------------------------------------------- strings
def pick(s, lang):
    """A string is either plain text or {"en": ..., "es": ...}."""
    if isinstance(s, dict):
        return s.get(lang) or s.get('en') or ''
    return '' if s is None else str(s)


def has_lang(s, lang):
    return (not isinstance(s, dict)) and lang == 'en' or (isinstance(s, dict) and bool(s.get(lang)))


class Ids:
    """Maps every finding / gap / prompt ID to the tab that owns its anchor."""

    def __init__(self, state):
        self.home = {}
        for f in state.get('findings', []):
            self.home[f['id']] = f.get('tab', 'viol')
        for g in state.get('structuralGaps', []):
            self.home[g['id']] = g.get('tab', 'arch')
        for p in state.get('prompts', []):
            self.home[p['id']] = p.get('tab', 'brief')
        self.unknown = set()


_INLINE = re.compile(r'\[\[([^\]\[]+)\]\]|\{(obs|inf|usr)\}|\{conf:(hi|med|lo)\}|\{pill:(ok|warn|bad|na):([^}]*)\}'
                     r'|`([^`]+)`|\*\*([^*]+)\*\*')
PROV = {'obs': ('observed', 'observado'), 'inf': ('inferred', 'inferido'), 'usr': ('from you', 'tu respuesta')}
CONF = {'hi': ('high confidence', 'confianza alta'), 'med': ('medium confidence', 'confianza media'),
        'lo': ('low confidence', 'confianza baja')}


def inline(text, lang, ids):
    """Escape, then apply the inline markup: `code`, **bold**, [[ID]], [[tab:anchor]],
    {obs} {inf} {usr}, {conf:med}, {pill:ok:Label}. Nothing else becomes markup."""
    li = 0 if lang == 'en' else 1

    def sub(m):
        ref, prov, conf, pk, pl, code, bold = m.groups()
        if ref:
            ref = html.unescape(ref)
            if ':' in ref:
                tab, anchor = ref.split(':', 1)
                label = anchor
            elif ref in ids.home:
                tab, anchor, label = ids.home[ref], ref, ref
            elif ref in dict((t[0], 1) for t in TAB_ORDER):
                tab, anchor = ref, ''
                label = next(t[2 + li] for t in TAB_ORDER if t[0] == ref)
            else:
                ids.unknown.add(ref)
                return esc(ref)
            href = f'#{tab}:{anchor}' if anchor else f'#{tab}'
            return f'<a class="xref" href="{esc(href)}">{esc(label)}</a>'
        if prov:
            return f'<span class="prov {prov}">{PROV[prov][li]}</span>'
        if conf:
            return f'<span class="conf {conf}">{CONF[conf][li]}</span>'
        if pk:
            return f'<span class="pill {pk}">{pl}</span>'
        if code:
            return f'<code>{code}</code>'
        return f'<b>{bold}</b>'

    return _INLINE.sub(sub, esc(text)).replace('\n\n', '<br><br>')


def inline_md(text, ids=None):
    """Same markup rendered for the Markdown mirror."""
    def sub(m):
        ref, prov, conf, pk, pl, code, bold = m.groups()
        if ref:
            return ref.split(':', 1)[-1]
        if prov:
            return f' _({PROV[prov][0]})_'
        if conf:
            return f' _({CONF[conf][0]})_'
        if pk:
            return pl
        if code:
            return f'`{code}`'
        return f'**{bold}**'
    return _INLINE.sub(sub, str(text))


def safe_code(s):
    """Escape source text; also split double-brace tokens so quoted templates never read
    as unfilled placeholders."""
    return esc(s).replace('{{', '{<i></i>{')


# ----------------------------------------------------------------- snippets
def read_snippet(root, block):
    """Return (rel_path, [(lineno, text, highlighted)]) for a snippet block. The text is
    read from disk; the content file never carries retyped source."""
    rel = block['file']
    if os.path.isabs(rel) or '..' in rel.replace('\\', '/').split('/'):
        raise ValueError(f'snippet path must be relative and inside the repo: {rel}')
    if is_secret_path(rel):
        raise ValueError(f'refusing to read a secret-shaped file into a report: {rel}')
    with open(os.path.join(root, rel), encoding='utf-8', errors='replace') as f:
        lines = f.read().split('\n')
    if 'needle' in block:
        hit = next((i for i, l in enumerate(lines, 1) if block['needle'] in l), None)
        if hit is None:
            raise ValueError(f'needle not found in {rel}: {block["needle"]!r}')
        start, end = hit - int(block.get('before', 0)), hit + int(block.get('after', 0))
    else:
        start, end = int(block['start']), int(block.get('end', block['start']))
    start, end = max(1, start), min(len(lines), end)
    if end - start > 60:
        raise ValueError(f'snippet too long ({end - start + 1} lines) in {rel}; split the claim')
    hl = block.get('hl', [block['needle']] if 'needle' in block else [])
    rows = []
    for n in range(start, end + 1):
        text = lines[n - 1]
        rows.append((n, text, any((isinstance(h, int) and h == n) or (isinstance(h, str) and h in text) for h in hl)))
    return rel, rows


# ----------------------------------------------------------------- verify allowlist
FIRST_OK = {'grep', 'ls', 'test', 'find', 'wc', 'jq', 'cat', 'stat', 'diff', 'git', 'sort', 'head', 'tail', 'tr', 'cut', 'uniq'}
LATER_OK = {'grep', 'wc', 'jq', 'sort', 'head', 'tail', 'tr', 'cut', 'uniq'}
GIT_OK = {'rev-parse', 'log', 'diff', 'ls-files', 'show', 'status', 'tag', 'shortlog', 'describe', 'for-each-ref'}
FIND_BAD = {'-exec', '-execdir', '-ok', '-okdir', '-delete', '-fprint', '-fprintf', '-fls', '-fprint0'}


def _outside_single_quotes(cmd):
    out, quoted = [], False
    for ch in cmd:
        if ch == "'":
            quoted = not quoted
            continue
        if not quoted:
            out.append(ch)
    return ''.join(out), quoted


def check_command(cmd):
    """Return None if the stored verify command is inside policy, otherwise the reason it
    is rejected. See references/state-schema.md, "Check before you execute"."""
    if not isinstance(cmd, str) or not cmd.strip():
        return 'empty command'
    if '\n' in cmd or '\r' in cmd:
        return 'contains a newline'
    bare, unterminated = _outside_single_quotes(cmd)
    if unterminated:
        return 'unterminated quote'
    for bad in ('`', '$'):
        if bad in bare:
            return f'contains {bad!r} outside single quotes (expansion or substitution)'
    try:
        lex = shlex.shlex(cmd, posix=True, punctuation_chars=True)
        lex.whitespace_split = True
        tokens = list(lex)
    except ValueError as err:
        return f'cannot parse: {err}'
    cleaned, i = [], 0
    while i < len(tokens):
        t = tokens[i]
        if t == '>' and cleaned and cleaned[-1] == '2' and i + 1 < len(tokens) and tokens[i + 1] == '/dev/null':
            cleaned.pop()
            i += 2
            continue
        cleaned.append(t)
        i += 1
    stages, cur = [], []
    for t in cleaned:
        if t == '|':
            stages.append(cur)
            cur = []
        elif t and all(c in '();<>|&' for c in t):
            return f'operator {t!r} is not allowed'
        else:
            cur.append(t)
    stages.append(cur)
    for n, st in enumerate(stages):
        if not st:
            return 'empty pipeline stage'
        prog = st[0]
        if '/' in prog:
            return f'program must be a bare name: {prog!r}'
        if prog not in (FIRST_OK if n == 0 else LATER_OK):
            return f'{prog!r} is not on the allowlist' + ('' if n == 0 else ' for a later pipeline stage')
        args = st[1:]
        if prog == 'git':
            sub = next((a for a in args if not a.startswith('-')), None)
            if args and args[0].startswith('-'):
                return 'git options before the subcommand are not allowed'
            if sub not in GIT_OK:
                return f'git {sub} is not a read-only subcommand on the allowlist'
        if prog == 'find' and any(a in FIND_BAD for a in args):
            return 'find with an executing or deleting action'
        if prog == 'sort' and any(a == '-o' or a.startswith('--output') for a in args):
            return 'sort writing to a file'
        for a in args:
            if a == '/dev/null':
                continue
            if a.startswith('~') or (a.startswith('/') and prog != 'grep' and prog != 'jq' and prog != 'tr' and prog != 'cut'):
                return f'path outside the repo: {a!r}'
            if re.search(r'(^|/)\.\.(/|$)', a):
                return f'path escapes the repo: {a!r}'
            if not a.startswith('-') and is_secret_path(a):
                return f'names a secret-shaped file: {a!r}'
    if stages[0][0] in ('grep', 'jq'):
        # the pattern is the first non-option argument; any later absolute path is a file
        seen_pattern = False
        for a in stages[0][1:]:
            if a.startswith('-') and a != '--':
                continue
            if a == '--':
                continue
            if not seen_pattern:
                seen_pattern = True
                continue
            if a.startswith('/') and a != '/dev/null':
                return f'path outside the repo: {a!r}'
    return None


def is_resolved(expect, result):
    expect = (expect or '').strip()
    result = (result or '').strip()
    if expect == 'non-empty':
        return result != ''
    if expect in ('empty', 'absent'):
        return result == ''
    return result == expect


# ----------------------------------------------------------------- contrast
def luminance(hexcol):
    h = hexcol.lstrip('#')
    if len(h) == 3:
        h = ''.join(c * 2 for c in h)
    r, g, b = [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    f = lambda c: c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4
    return 0.2126 * f(r) + 0.7152 * f(g) + 0.0722 * f(b)


def contrast(a, b):
    la, lb = luminance(a), luminance(b)
    return (max(la, lb) + 0.05) / (min(la, lb) + 0.05)


def effort_hours(ids, prompts):
    by = {p['id']: p for p in prompts}
    known = [BAND_HOURS[by[i]['effort']] for i in ids if by[i].get('effort') in BAND_HOURS]
    unknown = [i for i in ids if by[i].get('effort') not in BAND_HOURS]
    return sum(known), unknown
