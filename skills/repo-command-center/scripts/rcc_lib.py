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
import subprocess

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


POINTER = '.rcc-record'


def record_dir(top):
    """The record directory of a target root: the path in .rcc-record if that file exists,
    otherwise reports/. The lookup order is stated in SKILL.md, Step 0. Raises ValueError
    for a pointer that is not a relative path."""
    pointer = os.path.join(top, POINTER)
    if not os.path.isfile(pointer):
        return os.path.join(top, 'reports')
    with open(pointer, encoding='utf-8') as f:
        rel = next((line.strip() for line in f if line.strip()), '')
    if not rel:
        raise ValueError(f'{pointer} is empty; it must hold the record directory, relative to the target root')
    if rel.startswith('~') or os.path.isabs(rel):
        raise ValueError(f'{pointer} holds {rel!r}: the pointer must be a path relative to the target root, '
                         'because an absolute or home-relative path means something else on another machine')
    return os.path.normpath(os.path.join(top, rel))


def resolve_root(state, given=None, default=None):
    """Where the verify commands run. An explicit root wins. Otherwise, when the current
    directory is inside a git repository whose record (see record_dir) is this state file,
    that repository's top level. Otherwise `default`, or the parent of the state file's
    directory, which is the repo only when the record sits in reports/."""
    if given:
        return os.path.abspath(given)
    fallback = os.path.abspath(default or os.path.join(os.path.dirname(os.path.abspath(state)), '..'))
    try:
        p = subprocess.run(['git', 'rev-parse', '--show-toplevel'], capture_output=True, text=True)
    except OSError:
        return fallback
    top = p.stdout.strip() if p.returncode == 0 else ''
    if not top:
        return fallback
    try:
        candidate = os.path.join(record_dir(top), 'rcc-state.json')
    except ValueError as e:
        raise SystemExit(f'refused: {e}')
    if os.path.exists(candidate) and os.path.exists(state) and os.path.samefile(candidate, state):
        return top
    return fallback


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
    # lower-cased: on a case-insensitive filesystem ID_RSA opens id_rsa
    base = os.path.basename(path).lower()
    return any(fnmatch.fnmatchcase(base, g) for g in SECRET_GLOBS)


# one or two concrete names per secret glob, to ask "could this shell glob expand to one?"
_SECRET_SAMPLES = tuple(sorted({g.replace('*', v) for g in SECRET_GLOBS for v in ('', 'x', '.pub')} - {''}))


def glob_may_match_secret(pattern):
    """True when `pattern` holds a glob character and could expand to a secret-shaped name.
    A name-based check cannot see through a glob, so the glob is tried against sample names."""
    base = os.path.basename(pattern.rstrip('/')).lower()
    if not re.search(r'[*?\[]', base):
        return False
    return any(fnmatch.fnmatchcase(s, base) for s in _SECRET_SAMPLES)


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
FIND_BAD = {'-exec', '-execdir', '-ok', '-okdir', '-delete', '-fprint', '-fprintf', '-fls', '-fprint0', '-files0-from'}
FIND_PATTERN_OPTS = {'-name', '-iname', '-path', '-ipath', '-wholename', '-iwholename', '-regex', '-iregex'}
GIT_BAD_OPTS = ('--output', '--ext-diff', '--textconv')
GIT_TAG_LIST_OPTS = {'-l', '--list', '--contains', '--no-contains', '--points-at', '--merged', '--no-merged'}
GIT_TAG_WRITE_LONG = ('--delete', '--force', '--annotate', '--sign', '--local-user', '--message', '--file', '--edit',
                      '--create-reflog', '--cleanup', '--verify')
GIT_TAG_WRITE_SHORT = set('dfasumFev')
JQ_FILE_OPTS = ('-f', '--from-file', '--rawfile', '--slurpfile', '--argfile', '-L', '--library-path')
GREP_VALUE_SHORT = set('mABCdD')
_DOT_GLOB = re.compile(r'(^|/)\.[^/]*[*?\[]')
NAME_ONLY = {'ls', 'find', 'test', 'stat'}          # these print names or metadata, never file contents
SORT_BAD_LONG = ('--output', '--compress-program', '--temporary-directory')


def _abbrev(arg, full, minlen=3):
    """True when a long option is `full` or an abbreviation of it. getopt_long (and git's
    parser) accept any unambiguous prefix, so --outp=x is --output=x."""
    name = arg.split('=', 1)[0]
    return name.startswith('--') and len(name) >= minlen and full.startswith(name)


def _outside_single_quotes(cmd):
    out, quoted = [], False
    for ch in cmd:
        if ch == "'":
            quoted = not quoted
            continue
        if not quoted:
            out.append(ch)
    return ''.join(out), quoted


def _grep_args(args):
    """Split grep's arguments. Returns (reason, exempt) where `exempt` holds the indexes of
    the tokens that are patterns (free text, never a path). Everything else is checked as a path."""
    exempt, explicit, recursive, include, files = set(), False, False, False, []
    i, only_positionals = 0, False
    while i < len(args):
        a = args[i]
        if only_positionals or not a.startswith('-') or a == '-':
            files.append(i)
        elif a == '--':
            only_positionals = True
        elif a.startswith('--'):
            # abbreviations count: --regex=X is --regexp=X, --recurs is --recursive
            if _abbrev(a, '--file'):
                return 'grep --file reads patterns from a file', exempt
            if _abbrev(a, '--recursive') or _abbrev(a, '--dereference-recursive') or _abbrev(a, '--directories'):
                recursive = True
            if _abbrev(a, '--include', 5):
                val = a.split('=', 1)[1] if '=' in a else ''
                if not val.strip('*?.'):
                    return f'{a!r} matches every file; name an extension', exempt
                if _DOT_GLOB.search(val) or is_secret_path(val) or glob_may_match_secret(val):
                    return f'{a!r} can match a dotfile or a secret-shaped file', exempt
                include = include or a.startswith('--include=')
            if _abbrev(a, '--regexp'):
                explicit = True
                if '=' in a:
                    exempt.add(i)
                else:
                    exempt.add(i + 1)
                    i += 1
        else:
            cluster = a[1:]
            for n, c in enumerate(cluster):
                rest = cluster[n + 1:]
                if c == 'f':
                    return 'grep -f reads patterns from a file', exempt
                if c == 'e':
                    explicit = True
                    if rest:
                        exempt.add(i)
                    else:
                        exempt.add(i + 1)
                        i += 1
                    break
                if c in GREP_VALUE_SHORT:
                    if c in 'dD' and (rest or (args[i + 1] if i + 1 < len(args) else '')) == 'recurse':
                        recursive = True
                    if not rest:
                        exempt.add(i + 1)
                        i += 1
                    break
                if c in 'rR':
                    recursive = True
        i += 1
    if not explicit and files:
        exempt.add(files.pop(0))
    if recursive and not include:
        if not files or any(os.path.normpath(args[f]) in ('.', '*') for f in files):
            return 'recursive grep over the whole repo can read secret files; name a subdirectory or add --include=', exempt
    return None, exempt


def _path_reason(a, names_only=False):
    """Why a token that names a file is outside policy, or None. `names_only` is for programs
    that never print file contents, where a glob over secret-shaped names leaks nothing."""
    if a == '/dev/null':
        return None
    if a.startswith('~') or a.startswith('/'):
        return f'path outside the repo: {a!r}'
    if re.search(r'(^|/)\.\.(/|$)', a):
        return f'path escapes the repo: {a!r}'
    if _DOT_GLOB.search(a):
        return f'glob can match the parent directory or a dotfile: {a!r}'
    if is_secret_path(a) or (':' in a and is_secret_path(a.rsplit(':', 1)[1])):
        return f'names a secret-shaped file: {a!r}'
    if not names_only and (glob_may_match_secret(a) or glob_may_match_secret(a.rsplit(':', 1)[-1])):
        return f'glob can expand to a secret-shaped file: {a!r}'
    return None


def _stage_reason(prog, args):
    exempt = set()
    if prog == 'grep':
        why, exempt = _grep_args(args)
        if why:
            return why
    elif prog == 'jq':
        if any(a == o or a.startswith(o + '=') for a in args for o in JQ_FILE_OPTS):
            return 'jq option that reads another file'
        first = next((i for i, a in enumerate(args) if not a.startswith('-')), None)
        if first is not None:
            exempt.add(first)
    elif prog == 'tr':
        exempt = set(range(len(args)))
    elif prog == 'cut':
        exempt = {i for i, a in enumerate(args) if len(a) == 1 or (i and args[i - 1] == '-d')}
    elif prog == 'find':
        if any(a in FIND_BAD for a in args):
            return 'find with an executing or deleting action'
        exempt = {i for i, a in enumerate(args) if i and args[i - 1] in FIND_PATTERN_OPTS}
    elif prog == 'sort':
        for a in args:
            short = a.startswith('-') and not a.startswith('--') and len(a) > 1
            # -o may sit anywhere in a cluster (-uo FILE); -T names a directory to write temp files in
            if (short and set(a[1:]) & set('oT')) or any(_abbrev(a, o) for o in SORT_BAD_LONG):
                return 'sort writing to a file or running a program'
    elif prog == 'uniq':
        skip, positional = False, 0
        for a in args:
            if skip:
                skip = False
            elif a in ('-f', '-s', '-w'):
                skip = True
            elif not a.startswith('-'):
                positional += 1
        if positional > 1:
            return 'uniq with a second file argument writes to that file'
    elif prog == 'git':
        if args and args[0].startswith('-'):
            return 'git options before the subcommand are not allowed'
        sub = next((a for a in args if not a.startswith('-')), None)
        if sub not in GIT_OK:
            return f'git {sub} is not a read-only subcommand on the allowlist'
        if any(a.startswith(GIT_BAD_OPTS) or (a.split('=', 1)[0] != '--text' and any(_abbrev(a, o) for o in GIT_BAD_OPTS)) for a in args):
            return 'git option that writes a file or runs an external program'
        if sub == 'tag':
            rest = args[args.index('tag') + 1:]
            for a in rest:
                if a.startswith('--'):
                    if any(_abbrev(a, o) for o in GIT_TAG_WRITE_LONG):
                        return 'git tag in a form that creates, deletes or verifies a tag'
                elif a.startswith('-') and set(a[1:]) & GIT_TAG_WRITE_SHORT:
                    return 'git tag in a form that creates, deletes or verifies a tag'
            if any(not a.startswith('-') for a in rest) and not any(a.split('=', 1)[0] in GIT_TAG_LIST_OPTS for a in rest):
                return 'git tag with a name creates a tag; use -l to list'
    for i, a in enumerate(args):
        if i in exempt or a == '/dev/null':
            continue
        if _abbrev(a, '--files0-from', 4):
            return 'reads a list of file names from another file'
        if '=/' in a or '=~' in a:
            return f'option carries a path outside the repo: {a!r}'
        if a.startswith('-'):
            if re.search(r'(^|/|=)\.\.(/|$)', a):
                return f'path escapes the repo: {a!r}'
            if a.startswith('--') and '=' in a:
                val = a.split('=', 1)[1]
                if is_secret_path(val) or (prog != 'git' and (_DOT_GLOB.search(val) or glob_may_match_secret(val))):
                    return f'names or can match a secret-shaped file: {a!r}'
            continue
        why = _path_reason(a, prog in NAME_ONLY)
        if why:
            return why
    return None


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
    if '{' in bare:
        return "contains '{' outside single quotes (brace expansion)"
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
        why = _stage_reason(prog, st[1:])
        if why:
            return why
    return None


def is_resolved(expect, result):
    expect = (expect or '').strip()
    result = (result or '').strip()
    if expect == 'non-empty':
        return result != ''
    if expect in ('empty', 'absent'):
        return result == ''
    return result == expect


# Exit codes that mean "this program could not answer", as opposed to "the answer is no".
# grep 1 = no match, test 1 = false, ls on a missing path = "it is not there": all normal answers.
_ERROR_FROM = {'grep': 2, 'jq': 2, 'git': 2, 'find': 2, 'cat': 1, 'wc': 1, 'stat': 1}


def could_not_run(cmd, returncode):
    """Why an exit status means the verify command could not run, or None when its output
    is an answer. Under sh a pipeline's status is its last stage's, so that stage decides."""
    if returncode in (126, 127):
        return f'exit {returncode}: command not found or not executable'
    try:
        lex = shlex.shlex(cmd, posix=True, punctuation_chars=True)
        lex.whitespace_split = True
        toks = list(lex)
    except ValueError:
        return None
    last = 0
    for i, t in enumerate(toks):
        if t == '|':
            last = i + 1
    prog = toks[last] if last < len(toks) else ''
    floor = _ERROR_FROM.get(prog)
    if floor is not None and returncode >= floor:
        return f'exit {returncode} from {prog}: the command could not run (path gone, bad arguments or missing tool)'
    return None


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
