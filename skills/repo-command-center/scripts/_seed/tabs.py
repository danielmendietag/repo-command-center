"""Tab content as renderable blocks (HTML + Markdown mirror from the same data)."""
import os
from core import *
import svg as G

sk = SREL


def lum(h):
    h = h.lstrip('#'); r, g, b = [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    f = lambda c: c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4
    return 0.2126 * f(r) + 0.7152 * f(g) + 0.0722 * f(b)


def ratio(a, b):
    la, lb = lum(a), lum(b)
    return (max(la, lb) + 0.05) / (min(la, lb) + 0.05)


def sev_pill(s):
    k, en, es = SEV[s]
    return pill(k, en, es)


READY_DIMS = [
    # en, es, weight, score, prov, reasoning en, es, moves en, es
    ('Proven in use', 'Probada en uso', 25, 85, 'usr',
     'You report very heavy local use and no change needed for months. Not 100 because none of it is recorded.',
     'Reportas uso local muy intenso y ningún cambio necesario en meses. No es 100 porque nada está registrado.',
     'P-12', None),
    ('Instruction consistency', 'Consistencia de instrucciones', 20, 65, 'obs',
     'Three contradictions and one false claim across about 3,100 lines (V-01, V-02, V-04, V-08). The model resolves them by guessing.',
     'Tres contradicciones y una afirmación falsa en unas 3,100 líneas (V-01, V-02, V-04, V-08). El modelo las resuelve adivinando.',
     'P-03 · P-04', None),
    ('Manifest and packaging', 'Manifiesto y empaquetado', 15, 35, 'obs',
     'Description cut at 500 characters, no version, two copies kept in sync by hand (V-07, G-03).',
     'Descripción cortada en 500 caracteres, sin versión, dos copias sincronizadas a mano (V-07, G-03).',
     'P-01 · P-02', None),
    ('Evals and verification', 'Evals y verificación', 15, 10, 'obs',
     'No evals, no fixtures, no scripts. The only check is a runtime badge in the output (G-01, G-02).',
     'Sin evals, sin fixtures, sin scripts. La única revisión es un badge en runtime en la salida (G-01, G-02).',
     'P-12 · P-10', None),
    ('Documentation', 'Documentación', 10, 55, 'obs',
     'INSTALL.md is thorough and honest about limits. No README, CHANGELOG or LICENSE.',
     'INSTALL.md es completo y honesto sobre sus límites. No hay README, CHANGELOG ni LICENSE.',
     'P-01 · P-02', None),
    ('Safety posture', 'Postura de seguridad', 10, 55, 'obs',
     'Zero fails, three at-risk items; redaction rules are solid (F-A01, F-A03, F-A08).',
     'Cero fallas, tres puntos en riesgo; las reglas de redacción son sólidas (F-A01, F-A03, F-A08).',
     'P-07 · P-08 · P-09', None),
    ('Hygiene (no project residue)', 'Higiene (sin residuos de proyecto)', 5, 60, 'obs',
     'Two sites name a real project (V-06).', 'Dos sitios nombran un proyecto real (V-06).', 'P-06', None),
]
READINESS = round(sum(d[2] * d[3] for d in READY_DIMS) / 100)

OWASP = [
    # id, name en, es, state, finding en, es, evidence, action(prompt id or None), conf, needed en, es
    ('A08', 'Software and Data Integrity', 'Integridad de software y datos', 'warn',
     'Verify commands stored in a committed JSON are executed on the next run with no validation step. Also: unversioned package, no checksum.',
     'Los comandos verify guardados en un JSON versionado se ejecutan en la siguiente corrida sin validación. Además: paquete sin versión ni checksum.',
     'SKILL.md:130 · state-schema.md:98', 'F-A08', 'med'),
    ('A03', 'Injection', 'Inyección', 'warn',
     'No rule to escape repo-derived text entering the HTML, and no rule to treat repo content as data. Inferred from absence; no injected report seen.',
     'No hay regla para escapar el texto del repo que entra al HTML, ni para tratar el contenido del repo como datos. Inferido por ausencia; no se ha visto un reporte inyectado.',
     'grep: no rule · tab-depth.md:53', 'F-A03', 'med'),
    ('A01', 'Broken Access Control', 'Control de acceso roto', 'warn',
     'Tool grant is wider than use: Bash unrestricted, WebFetch granted and named by no instruction. Read-only is prose.',
     'El permiso de herramientas es más amplio que el uso: Bash sin restricción, WebFetch otorgado y sin instrucción que lo nombre. El solo-lectura es prosa.',
     'SKILL.md:16 · INSTALL.md:77', 'F-A01', 'med'),
    ('A02', 'Cryptographic Failures', 'Fallas criptográficas', 'ok',
     'No crypto of its own. Secret handling is covered three times: redact in snippets, never reproduce in prompts, reports get emailed.',
     'No tiene criptografía propia. El manejo de secretos está cubierto tres veces: redactar en snippets, nunca reproducir en prompts, los reportes se envían por correo.',
     'SKILL.md:309 · tab-depth.md:36 · prompt-library.md:210', None, 'hi'),
    ('A04', 'Insecure Design', 'Diseño inseguro', 'ok',
     'Design intent is explicit: evidence before judgment, blocking interview, provenance and confidence on claims, Not Assessable as a legitimate answer.',
     'La intención de diseño es explícita: evidencia antes que juicio, entrevista bloqueante, procedencia y confianza en las afirmaciones, No evaluable como respuesta legítima.',
     'SKILL.md:20–43 · owasp-checklist.md:7–21', None, 'hi'),
    ('A06', 'Vulnerable and Outdated Components', 'Componentes vulnerables u obsoletos', 'ok',
     'Zero dependencies. The shell has no external URL, link, import or src. The one outdated component is a standard, not code (V-05).',
     'Cero dependencias. El shell no tiene URL externa, link, import ni src. El único componente desactualizado es un estándar, no código (V-05).',
     'report-shell.html (grep: 0 network refs)', None, 'hi'),
    ('A05', 'Security Misconfiguration', 'Configuración insegura', 'na',
     'Nothing deployable. Harness permission mode and settings decide what Bash may do; not in this folder.',
     'Nada desplegable. El modo de permisos y los settings del harness deciden qué puede hacer Bash; no están en esta carpeta.',
     '—', None, None),
    ('A07', 'Identification and Authentication', 'Identificación y autenticación', 'na',
     'The skill authenticates nothing; gh, az and glab use whatever session exists on the machine.',
     'La skill no autentica nada; gh, az y glab usan la sesión que exista en la máquina.',
     '—', None, None),
    ('A09', 'Logging and Monitoring', 'Logging y monitoreo', 'na',
     'No run log exists: what a run read, executed and cost is not recorded anywhere. See G-04 for the cost half.',
     'No existe log de corrida: qué leyó, ejecutó y costó una corrida no queda registrado. Ver G-04 para la parte de costo.',
     '—', None, None),
    ('A10', 'Server-Side Request Forgery', 'SSRF', 'na',
     'No instruction fetches a URL. The unused WebFetch grant is handled under A01.',
     'Ninguna instrucción descarga una URL. El permiso de WebFetch sin uso se trata en A01.',
     '—', None, None),
]
OW_NEED = {
    'A05': ('your harness settings.json and permission mode', 'tu settings.json del harness y el modo de permisos'),
    'A07': ('nothing in scope; reassess only if the skill ever stores a credential', 'nada en alcance; reevaluar solo si la skill llega a guardar una credencial'),
    'A09': ('session transcripts or usage data from real runs', 'transcripciones de sesión o datos de uso de corridas reales'),
    'A10': ('nothing in scope while no instruction fetches URLs', 'nada en alcance mientras ninguna instrucción descargue URLs'),
}
OW_COUNT = {k: sum(1 for o in OWASP if o[3] == k) for k in ('bad', 'warn', 'ok', 'na')}

TARGET = {
    'V-01': ('One question budget, owned by interview.md', 'Un solo presupuesto de preguntas, en interview.md'),
    'V-02': ('Prose names only placeholders that exist', 'La prosa solo nombra placeholders que existen'),
    'V-03': ('Every text variable ≥ 4.5:1 on all three surfaces, both themes', 'Cada variable de texto ≥ 4.5:1 en las tres superficies, ambos temas'),
    'V-04': ('No English chrome in ES mode', 'Sin chrome en inglés en modo ES'),
    'V-05': ('Edition named once, IDs carried by an explicit rule', 'Edición nombrada una vez, IDs conservados por una regla explícita'),
    'V-06': ('Zero project names in distributable files', 'Cero nombres de proyecto en archivos distribuibles'),
    'V-07': ('Complete description, version, author, license', 'Descripción completa, versión, autor, licencia'),
    'V-08': ('A documented path for non-git and packaged targets', 'Una ruta documentada para objetivos sin git y empaquetados'),
    'V-09': ('Placeholder check ignores quoted code', 'El chequeo de placeholders ignora el código citado'),
    'F-A01': ('Grant equals use', 'El permiso es igual al uso'),
    'F-A03': ('Escape rule and data-not-instructions rule written down', 'Regla de escape y regla de datos-no-instrucciones por escrito'),
    'F-A08': ('Stored commands pass an allowlist before running', 'Los comandos guardados pasan una allowlist antes de ejecutarse'),
    'G-01': ('Scripts render, check and verify; the model writes content once', 'Los scripts renderizan, revisan y verifican; el modelo escribe el contenido una vez'),
    'G-02': ('Three fixtures with mechanical pass criteria, one recorded pass', 'Tres fixtures con criterios mecánicos, una pasada registrada'),
    'G-03': ('Git history, version 1.0.0, changelog', 'Historial git, versión 1.0.0, changelog'),
    'G-04': ('Lean mode, language flag, bytes recorded per run', 'Modo lean, flag de idioma, bytes registrados por corrida'),
}


def build(ctx):
    V = ctx['verify']
    sz = ctx['sizes']
    T = {}
    F = {f[0]: f for f in FINDINGS}
    GP = {g[0]: g for g in GAPS}

    # ---------- measured inputs
    fsz = lambda rel: os.path.getsize(os.path.join(ROOT, sk + rel))
    refs = sorted(os.listdir(os.path.join(ROOT, sk, 'references')))
    ref_tot = sum(fsz('references/' + r) for r in refs)
    in_base = fsz('SKILL.md') + ref_tot - fsz('references/mobile-release.md') + fsz('assets/report-shell.html')
    ctx['in_base'] = in_base
    fetch_hits = sh("grep -rn 'WebFetch' skills | cut -c1-110")
    assert fetch_hits.count('\n') == 0 and 'SKILL.md:16' in fetch_hits, fetch_hits  # the grant is the only occurrence

    # =====================================================================  ARCH
    mod_rows = []
    roles = {
        'SKILL.md': (('Entry point: trigger description, Steps 0–4, tab list, writing standards', 'Punto de entrada: descripción de disparo, Pasos 0–4, lista de tabs, estándares de escritura'), 'always'),
        'INSTALL.md': (('Placement per surface; frontmatter rationale. Not read by the model', 'Colocación por superficie; razones del frontmatter. El modelo no lo lee'), 'never'),
        'references/evidence-map.md': (('Platform detection, per-stack commands, violation heuristics', 'Detección de plataforma, comandos por stack, heurísticas de violaciones'), 'Step 1'),
        'references/baseline-diff.md': (('Baseline vs delta mode, ID permanence, delta strip', 'Modo baseline vs delta, permanencia de IDs, franja delta'), 'Step 1'),
        'references/state-schema.md': (('rcc-state.json schema, verify commands, escalation', 'Esquema de rcc-state.json, comandos verify, escalamiento'), 'Step 1, 4'),
        'references/interview.md': (('Question banks by repo type, lifecycle calibration', 'Bancos de preguntas por tipo de repo, calibración por ciclo de vida'), 'Step 2'),
        'references/design-system.md': (('Palette extraction, contrast floor', 'Extracción de paleta, mínimo de contraste'), 'Step 3'),
        'references/tab-depth.md': (('Per-tab minimums, traceability matrix', 'Mínimos por tab, matriz de trazabilidad'), 'Step 3'),
        'references/diagrams.md': (('Diagram inventory, SVG constraints, animation', 'Inventario de diagramas, restricciones SVG, animación'), 'Step 3'),
        'references/prompt-library.md': (('Prompt anatomy, placement, effort bands', 'Anatomía de prompts, colocación, bandas de esfuerzo'), 'Step 3'),
        'references/owasp-checklist.md': (('OWASP 2021 categories mapped to static signals', 'Categorías OWASP 2021 mapeadas a señales estáticas'), 'Step 3'),
        'references/mobile-release.md': (('iOS/Android store readiness', 'Preparación para tiendas iOS/Android'), 'mobile only'),
        'references/output-formats.md': (('Output set, Markdown mirror rules, six self-checks', 'Conjunto de salidas, reglas del espejo Markdown, seis self-checks'), 'Step 4'),
        'assets/report-shell.html': (('Template: palette, layout, tabs, i18n, animation, runtime self-check', 'Plantilla: paleta, layout, tabs, i18n, animación, self-check en runtime'), 'Step 3'),
    }
    for rel, (role, when) in roles.items():
        n_lines = len(read(sk + rel)) - 1
        inbound = int(sh(f"grep -rho '{rel.split('/')[-1]}' skills --include=*.md | wc -l").strip() or 0)
        mod_rows.append([f'<code>{rel}</code>', role, when, str(n_lines), f'{fsz(rel):,}', str(inbound)])
    mod_rows.append(['<code>.claude-plugin/plugin.json</code>', ('Plugin wrapper: name and description only', 'Envoltura de plugin: solo nombre y descripción'), 'install', '1', '558', '0'])

    gap_rows = []
    for g in GAPS:
        gap_rows.append([f'<b>{g[0]}</b>', (g[3], g[4]), sev_pill(g[1]) + conf(g[2]),
                         f'<code>{e(g[6])}</code> → <code>{e(V[g[0]]) or "∅"}</code>', xs(g[8])])
    gap_cost = Table(
        [('Gap', 'Brecha'), ('Evidence that implies it should exist', 'Evidencia de que debería existir'), ('Cost of not having it', 'Costo de no tenerla')],
        [
            [X('G-01'), ('<code>state-schema.md</code> line 3: "The HTML report is a <i>rendering</i>." Six mechanical checks in <code>output-formats.md</code>; a contrast formula in <code>design-system.md</code> that nothing runs.',
                         '<code>state-schema.md</code> línea 3: "The HTML report is a <i>rendering</i>." Seis chequeos mecánicos en <code>output-formats.md</code>; una fórmula de contraste en <code>design-system.md</code> que nadie ejecuta.'),
             ('Output tokens on every run (see ' + x('stack', 'cost') + '), and checks that depend on the model reading its own markup.',
              'Tokens de salida en cada corrida (ver ' + x('stack', 'cost') + '), y chequeos que dependen de que el modelo lea su propio markup.')],
            [X('G-02'), ('Your release bar (interview Q6). Two past failures narrated in <code>diagrams.md:43</code> and <code>baseline-diff.md:30</code>.',
                         'Tu definición de release (entrevista P6). Dos fallas pasadas narradas en <code>diagrams.md:43</code> y <code>baseline-diff.md:30</code>.'),
             ('Any edit to a 3,100-line prompt is tested by the next real audit. Regressions surface in a stakeholder report.',
              'Cualquier edición a un prompt de 3,100 líneas se prueba en la siguiente auditoría real. Las regresiones aparecen en un reporte para stakeholders.')],
            [X('G-03'), ('Two identical copies plus a zip; reference mtimes of 1980-01-01; prose that says "earlier versions".',
                         'Dos copias idénticas más un zip; mtimes de 1980-01-01 en las referencias; prosa que dice "earlier versions".'),
             ('One bad edit or deletion has no undo. A report cannot say which skill version produced it.',
              'Una mala edición o un borrado no tiene deshacer. Un reporte no puede decir qué versión de la skill lo produjo.')],
            [X('G-04'), ('Interview Q8: tokens per report is your only complaint. The word "token" appears nowhere in the skill as a cost.',
                         'Entrevista P8: los tokens por reporte son tu única queja. La palabra "token" no aparece en la skill como costo.'),
             ('Every run pays for two languages and four output forms whether or not anyone reads them.',
              'Cada corrida paga dos idiomas y cuatro formas de salida, se lean o no.')],
        ])

    T['arch'] = dict(
        title=('Architectural Overview', 'Panorama arquitectónico'),
        blocks=[
            P('This is a prompt-only skill: one entry file, eleven rule files loaded on demand, one HTML template, and a plugin wrapper. '
              'The design is progressive disclosure and it holds — every reference is named in SKILL.md and every named file exists. '
              'What the architecture lacks is an execution layer: the skill defines deterministic work (render, check, verify) and leaves all of it to the model. '
              'That absence is where your token bill comes from.',
              'Es una skill de solo prompts: un archivo de entrada, once archivos de reglas que se cargan bajo demanda, una plantilla HTML y una envoltura de plugin. '
              'El diseño es de divulgación progresiva y se sostiene: cada referencia está nombrada en SKILL.md y cada archivo nombrado existe. '
              'Lo que le falta a la arquitectura es una capa de ejecución: la skill define trabajo determinista (renderizar, revisar, verificar) y se lo deja todo al modelo. '
              'De esa ausencia sale tu cuenta de tokens.', 'sub'),
            Fig(G.topology, 'File topology. Solid arrow: SKILL.md loads references and the shell. Dashed: wraps / describes. Source: directory listing and a grep of every <code>references/*.md</code> mention (all 11 resolve).',
                'Topología de archivos. Flecha sólida: SKILL.md carga referencias y el shell. Punteada: envuelve / describe. Fuente: listado del directorio y grep de cada mención a <code>references/*.md</code> (las 11 resuelven).',
                'flowchart LR\n  PJ[plugin.json] -.wraps.-> SK[SKILL.md]\n  IN[INSTALL.md] -.describes.-> SK\n  SK --> REF[11 references/*.md]\n  SK --> SH[assets/report-shell.html]\n  SK --> OUT[reports/: rcc-state.json, HTML, MD, prompts]'),
            H3('Layers & boundaries', 'Capas y fronteras'),
            Fig(G.layers, 'Instruction layers, top to bottom. Amber: the trigger layer has a truncated copy. Red dashed: the execution layer does not exist. Source: file contents.',
                'Capas de instrucciones, de arriba hacia abajo. Ámbar: la capa de disparo tiene una copia truncada. Rojo punteado: la capa de ejecución no existe. Fuente: contenido de los archivos.'),
            Table([('File', 'Archivo'), ('Role', 'Rol'), ('Loaded', 'Se carga'), ('Lines', 'Líneas'), ('Bytes', 'Bytes'), ('Mentions', 'Menciones')], mod_rows),
            P('Entry points: <code>skills/repo-command-center/SKILL.md</code> (slash command and autonomous trigger via the frontmatter description). '
              'Owner of every file: you. "Mentions" counts how often other Markdown files name the file — a proxy for coupling.',
              'Puntos de entrada: <code>skills/repo-command-center/SKILL.md</code> (comando slash y disparo autónomo vía la descripción del frontmatter). '
              'Dueño de cada archivo: tú. "Menciones" cuenta cuántas veces otros archivos Markdown nombran al archivo — una aproximación al acoplamiento.'),
            H3('Key flows', 'Flujos clave'),
            Fig(G.seq_baseline, 'Baseline run, as executed today for this report. Amber bands are the steps where output volume concentrates (' + x('stack', 'cost') + ').',
                'Corrida baseline, tal como se ejecutó hoy para este reporte. Las bandas ámbar son los pasos donde se concentra el volumen de salida (' + x('stack', 'cost') + ').',
                'sequenceDiagram\n  participant U as You\n  participant C as Claude + SKILL.md\n  participant R as references + shell\n  participant T as Target repo\n  participant B as Bash\n  participant O as reports/\n  U->>C: /repo-command-center\n  C->>B: Step 0 probe tools\n  C->>R: read evidence-map, baseline-diff, interview\n  C->>T: Step 1 sweep\n  C->>O: look for prior state (none = baseline)\n  C-->>U: Step 2 interview (blocking)\n  U->>C: answers\n  C->>R: read 7 more references + shell\n  C->>C: Step 3 write every tab twice\n  C->>C: self-check own markup\n  C->>O: Step 4 write JSON, HTML, MD, prompts\n  C-->>U: path + three findings'),
            Fig(G.seq_delta, 'Delta run. <b>Not executed in this run</b> (no prior report exists) — traced from SKILL.md Step 1, state-schema.md and baseline-diff.md. Red band: step 4 is ' + X('F-A08') + '.',
                'Corrida delta. <b>No se ejecutó en esta corrida</b> (no hay reporte previo) — trazada desde SKILL.md Paso 1, state-schema.md y baseline-diff.md. Banda roja: el paso 4 es ' + X('F-A08') + '.',
                'sequenceDiagram\n  participant U as You\n  participant C as Claude + SKILL.md\n  participant B as Bash\n  participant T as Target repo\n  participant O as reports/\n  U->>C: /repo-command-center\n  C->>O: read rcc-state.json\n  O-->>C: findings, verify.cmd, ledger\n  C->>B: execute each verify.cmd as stored (F-A08)\n  B-->>C: output vs expectResolved\n  C->>B: git log / diff since recorded commit\n  C->>T: sweep for new findings\n  C->>C: match before numbering\n  C->>O: overwrite state, write new renderings\n  C-->>U: landed / regressed / new'),
            H3('Pattern assessment', 'Evaluación de patrones'),
            Snip(sk + 'SKILL.md', '## Reference files', 0, 8, 'composition root',
                 'The wiring: each reference is bound to the step that reads it. This is the closest thing the skill has to a composition root.',
                 'El cableado: cada referencia queda ligada al paso que la lee. Es lo más parecido a un composition root que tiene la skill.',
                 ['Read during Step 1', 'Read when building tab 5', 'Read only']),
            Snip(sk + 'references/state-schema.md', 'The HTML report is a *rendering*', 0, 1, 'boundary holds',
                 'A boundary that is stated cleanly and repeated consistently in SKILL.md:125 and baseline-diff.md:13: the JSON is the record, HTML is derived.',
                 'Una frontera bien enunciada y repetida de forma consistente en SKILL.md:125 y baseline-diff.md:13: el JSON es el registro, el HTML es derivado.'),
            Snip(sk + 'references/output-formats.md', '## Self-check before delivering', 0, 14, 'boundary missing',
                 'The boundary that does not exist: six checks that are pure string operations, assigned to the model. The same record/rendering split above implies a renderer; none exists (G-01).',
                 'La frontera que no existe: seis chequeos que son operaciones puras de cadenas, asignados al modelo. La misma separación registro/renderizado de arriba implica un renderizador; no existe (G-01).',
                 ['Every rail button', 'Every `a.xref`', 'No duplicate', 'Every `details.prompt`', 'Every `{{PLACEHOLDER}}`', 'Both languages']),
            Card('<b>Verdict: progressive-disclosure skill, well layered, with no execution layer.</b> ' + conf('hi') +
                 '<br>Evidence for: 11 of 11 references resolve; each is bound to one step; the template is isolated in <code>assets/</code>; '
                 '<code>diff -rq</code> against the installed copy prints nothing. Evidence against: rules restated across files have drifted '
                 '(' + xs(['V-01', 'V-02', 'V-04']) + '), and everything mechanical is done by the model (' + X('G-01') + ').',
                 '<b>Veredicto: skill de divulgación progresiva, bien estratificada, sin capa de ejecución.</b> ' + conf('hi') +
                 '<br>A favor: 11 de 11 referencias resuelven; cada una está ligada a un paso; la plantilla está aislada en <code>assets/</code>; '
                 '<code>diff -rq</code> contra la copia instalada no imprime nada. En contra: las reglas repetidas entre archivos han derivado '
                 '(' + xs(['V-01', 'V-02', 'V-04']) + '), y todo lo mecánico lo hace el modelo (' + X('G-01') + ').'),
            H3('Structural gaps — what should exist and does not', 'Brechas estructurales — lo que debería existir y no existe'),
            Table([('ID', 'ID'), ('Missing piece', 'Pieza faltante'), ('Severity', 'Severidad'), ('Verify → result today', 'Verify → resultado hoy'), ('Prompt', 'Prompt')],
                  gap_rows, ids=[g[0] for g in GAPS]),
            gap_cost,
            H3('Decision D-1 — who renders the report', 'Decisión D-1 — quién renderiza el reporte'),
            Table([('Option', 'Opción'), ('What changes', 'Qué cambia'), ('Gets you', 'Qué obtienes'), ('Costs', 'Qué cuesta')], [
                [('<b>a · Model renders (today)</b>', '<b>a · Renderiza el modelo (hoy)</b>'),
                 ('Nothing', 'Nada'),
                 ('Works on every surface including claude.ai with no shell', 'Funciona en todas las superficies, incluida claude.ai sin shell'),
                 ('The current bill; checks stay a matter of attention', 'La cuenta actual; los chequeos siguen dependiendo de la atención')],
                [('<b>b · Script renders from JSON</b>', '<b>b · Un script renderiza desde JSON</b>'),
                 ('Model writes one content JSON; <code>render.py</code> emits HTML, MD, prompt files', 'El modelo escribe un JSON de contenido; <code>render.py</code> emite HTML, MD y prompts'),
                 ('Largest saving; mirror and prompt files become free; checks become exit codes', 'El mayor ahorro; el espejo y los prompts salen gratis; los chequeos se vuelven exit codes'),
                 ('~multi-day (' + X('P-10') + '); needs Python and shell; a content schema to maintain', '~varios días (' + X('P-10') + '); requiere Python y shell; un esquema de contenido que mantener')],
                [('<b>c · Hybrid</b>', '<b>c · Híbrido</b>'),
                 ('Script handles chrome, tables, snippets by line range, MD and prompts; model still writes SVG and prose', 'El script maneja chrome, tablas, snippets por rango de líneas, MD y prompts; el modelo sigue escribiendo SVG y prosa'),
                 ('Most of b with less schema', 'La mayor parte de b con menos esquema'),
                 ('Two code paths to keep honest', 'Dos caminos de código que mantener alineados')],
            ]),
            P('This report was produced with option c as a one-off: a throwaway Python generator read snippets from the files by needle, rendered tables to both HTML and Markdown, and ran the verify commands. The measured result is in ' + x('stack', 'cost') + '. The choice is yours; ' + X('P-10') + ' will not start without it.',
              'Este reporte se produjo con la opción c como caso único: un generador desechable en Python leyó los snippets de los archivos por aguja, renderizó tablas a HTML y Markdown, y ejecutó los comandos verify. El resultado medido está en ' + x('stack', 'cost') + '. La decisión es tuya; ' + X('P-10') + ' no empieza sin ella.'),
            P('Larger system: none. You described this as personal and standalone, with a possible future in a committed repo. Each gap is assessed against that ambition in ' + x('dist', 'dist-rec') + '.',
              'Sistema mayor: ninguno. La describiste como personal e independiente, con un posible futuro en un repo versionado. Cada brecha se evalúa contra esa ambición en ' + x('dist', 'dist-rec') + '.'),
        ],
        prompts=['P-01', 'P-10'],
        note=('P-01 is the first step of every path. P-10 is the largest item in the report and waits on decision D-1.',
              'P-01 es el primer paso de todas las rutas. P-10 es el elemento más grande del reporte y espera la decisión D-1.'))

    # =====================================================================  STACK
    def tok(b):
        return f'≈{b / 4000:.0f}k'
    in_rows = [
        (('SKILL.md', 'SKILL.md'), fsz('SKILL.md'), 'a'),
        (('10 references (non-mobile)', '10 referencias (sin móvil)'), ref_tot - fsz('references/mobile-release.md'), 'a'),
        (('report-shell.html', 'report-shell.html'), fsz('assets/report-shell.html'), 'a'),
    ]
    cost_blocks = []
    if sz:
        out_rows = [
            (('HTML — English content + markup', 'HTML — contenido en inglés + markup'), sz['html'] - sz['es'] - sz['svg_es'] - sz['shell_fixed'], 'w'),
            (('HTML — Spanish strings', 'HTML — cadenas en español'), sz['es'], 'b'),
            (('HTML — diagrams, Spanish copy', 'HTML — diagramas, copia en español'), sz['svg_es'], 'b'),
            (('HTML — shell CSS + JS (copied)', 'HTML — CSS + JS del shell (copiado)'), sz['shell_fixed'], 'm'),
            (('Markdown mirror', 'Espejo Markdown'), sz['md'], 'b'),
            (('12 prompt files', '12 archivos de prompt'), sz['prompts'], 'b'),
            (('rcc-state.json', 'rcc-state.json'), sz['json'], 'o'),
        ]
        allr = in_rows + out_rows
        mx = max(r[1] for r in allr)
        bars = lambda lang: G.hbars(f'tk-{lang}', lang, [(r[0], r[1], r[2], f'{r[1]:,} B {tok(r[1])}') for r in allr], 'B', mx)
        tot_out = sz['html'] + sz['md'] + sz['prompts'] + sz['json']
        dup = sz['es'] + sz['svg_es'] + sz['md'] + sz['prompts']
        cost_blocks = [
            Fig(bars, 'Bytes read (blue) and written (other colours) for this run. Red rows restate content that already exists in another row. Token figures divide bytes by 4 and are '
                'estimates; Spanish and markup usually tokenize worse than that.',
                'Bytes leídos (azul) y escritos (otros colores) en esta corrida. Las filas rojas repiten contenido que ya existe en otra fila. Las cifras de tokens dividen bytes entre 4 y son '
                'estimaciones; el español y el markup suelen tokenizar peor.'),
            Table([('Measure', 'Medida'), ('Bytes', 'Bytes'), ('Share', 'Proporción'), ('Source', 'Fuente')], [
                [('Instructions read on a non-mobile baseline', 'Instrucciones leídas en un baseline sin móvil'), f'{in_base:,}', '—', prov('obs')],
                [('All four output forms', 'Las cuatro formas de salida'), f'{tot_out:,}', '100%', prov('obs')],
                [('Restated content: Spanish strings and diagram copies + Markdown mirror + prompt files', 'Contenido repetido: cadenas y copias de diagramas en español + espejo Markdown + archivos de prompt'),
                 f'{dup:,}', f'{dup / tot_out:.0%}', prov('obs')],
                [('Briefing repeated inside prompt files (12 ×)', 'Briefing repetido dentro de los prompts (12 ×)'), f'{sz["briefing"] * 12:,}', f'{sz["briefing"] * 12 / tot_out:.0%}', prov('obs')],
                [('Generator source that produced all of the above', 'Código del generador que produjo todo lo anterior'), f'{sz["gen"]:,}', f'{sz["gen"] / tot_out:.0%}', prov('obs')],
            ]),
            P(f'Reading: <b>{dup / tot_out:.0%} of the bytes this run wrote are a second copy of something already written</b> — the same sentence in Spanish, the same diagram with Spanish labels, the same table in Markdown, the same briefing in twelve files. '
              f'These are the sizes of this run\'s artifacts, produced by a generator; a run where the model writes the files directly emits a comparable volume as output tokens, though its markup would differ. '
              f'The generator itself is {sz["gen"]:,} bytes ({sz["gen"] / tot_out:.0%} of the output) and still carries both languages; its Spanish strings alone are {sz["es"]:,} bytes of that. ' + conf('med') +
              ' One run is one data point, and this target is small — on a large repo the snippet and table volume grows while the fixed costs stay.',
              f'Lectura: <b>el {dup / tot_out:.0%} de los bytes que escribió esta corrida son una segunda copia de algo ya escrito</b> — la misma frase en español, el mismo diagrama con etiquetas en español, la misma tabla en Markdown, el mismo briefing en doce archivos. '
              f'Son los tamaños de los artefactos de esta corrida, producidos por un generador; una corrida donde el modelo escribe los archivos directamente emite un volumen comparable como tokens de salida, aunque su markup sería distinto. '
              f'El generador mismo pesa {sz["gen"]:,} bytes ({sz["gen"] / tot_out:.0%} de la salida) y todavía lleva ambos idiomas; solo sus cadenas en español son {sz["es"]:,} bytes de eso. ' + conf('med') +
              ' Una corrida es un solo dato, y este objetivo es pequeño — en un repo grande crece el volumen de snippets y tablas mientras los costos fijos se mantienen.'),
        ]

    T['stack'] = dict(
        title=('Tech Stack', 'Stack técnico'),
        blocks=[
            P('There is no code stack. The runtime is your local harness; the "dependencies" are six granted tools, three optional CLIs and one external standard. '
              'Nothing is version-pinned because nothing has a version — including the skill. The section that matters here is the cost profile, since tokens per report is the one problem you named.',
              'No hay stack de código. El runtime es tu harness local; las "dependencias" son seis herramientas otorgadas, tres CLIs opcionales y un estándar externo. '
              'Nada tiene versión fijada porque nada tiene versión — incluida la skill. La sección que importa aquí es el perfil de costo, ya que los tokens por reporte son el único problema que nombraste.', 'sub'),
            Fig(G.stack_topo, 'Runtime topology. Green: tool used by some instruction. Amber: granted more widely than used. Dashed: optional, probed in Step 0. Source: SKILL.md frontmatter line 16 and Step 0.',
                'Topología de runtime. Verde: herramienta usada por alguna instrucción. Ámbar: otorgada con más amplitud que su uso. Punteado: opcional, se sondea en el Paso 0. Fuente: frontmatter de SKILL.md línea 16 y Paso 0.'),
            Table([('Tier', 'Capa'), ('Component', 'Componente'), ('Current', 'Actual'), ('Latest', 'Última'), ('Gap', 'Brecha')], [
                [('Runtime', 'Runtime'), ('Local agent harness', 'Harness de agente local'), ('not pinned', 'sin fijar'), '—', ('none recorded; reports do not say which harness or model produced them', 'no se registra; los reportes no dicen qué harness o modelo los produjo')],
                [('Format', 'Formato'), 'SKILL.md frontmatter', 'name · description · allowed-tools', '—', ('<code>argument-hint</code> omitted on purpose (INSTALL.md:71)', '<code>argument-hint</code> omitido a propósito (INSTALL.md:71)')],
                [('Packaging', 'Empaquetado'), '.claude-plugin/plugin.json', ('name + description', 'name + description'), '—', ('no version, author, license · ' + X('V-07'), 'sin versión, autor, licencia · ' + X('V-07'))],
                [('Template', 'Plantilla'), 'HTML5 · CSS custom properties · vanilla JS', ('0 dependencies', '0 dependencias'), '—', ('none — by design', 'ninguna — por diseño')],
                [('Data', 'Datos'), 'rcc-state.json', 'schema 1', '—', ('no edition or size fields · ' + xs(['V-05', 'G-04']), 'sin campos de edición ni tamaño · ' + xs(['V-05', 'G-04']))],
                [('Standard', 'Estándar'), 'OWASP Top 10', '2021', '2025', ('one edition behind · ' + X('V-05'), 'una edición atrás · ' + X('V-05'))],
                [('CI', 'CI'), '—', ('none', 'ninguno'), '—', ('not a git repo · ' + X('G-03'), 'no es un repo git · ' + X('G-03'))],
                [('Test', 'Pruebas'), '—', ('none', 'ninguna'), '—', X('G-02')],
            ]),
            H3('Consumed services', 'Servicios consumidos'),
            Table([('Service', 'Servicio'), ('Used for', 'Para qué'), ('Owner', 'Dueño'), ('Contract', 'Contrato'), ('Match', 'Coincide')], [
                ['<code>git</code>', ('History, branches, census', 'Historial, ramas, censo'), 'local', ('porcelain output', 'salida porcelain'), ('census has no non-git fallback · ' + X('V-08'), 'el censo no tiene alternativa sin git · ' + X('V-08'))],
                ['<code>gh</code>', ('PRs, issues, Dependabot alerts', 'PRs, issues, alertas de Dependabot'), 'GitHub', ('JSON fields named in evidence-map.md:136–138', 'campos JSON nombrados en evidence-map.md:136–138'), ('not exercised: no remote', 'no ejercitado: sin remoto')],
                ['<code>az</code> · <code>glab</code>', ('Azure DevOps / GitLab equivalents', 'Equivalentes en Azure DevOps / GitLab'), ('vendor', 'proveedor'), ('command names only', 'solo nombres de comando'), ('not installed here', 'no instalados aquí')],
                ['<code>jq</code> · <code>cloc</code>', ('Probed in Step 0', 'Se sondean en el Paso 0'), 'local', '—', ('<code>cloc</code> probed, never used afterwards', '<code>cloc</code> se sondea y nunca se usa después')],
                ['WebFetch', ('Nothing', 'Nada'), ('harness', 'harness'), '—', ('granted, named by no instruction · ' + X('F-A01'), 'otorgado, ninguna instrucción lo nombra · ' + X('F-A01'))],
            ]),
            Snip(sk + 'SKILL.md', 'allowed-tools:', 2, 1, 'stack', 'The whole dependency manifest: one line.', 'Todo el manifiesto de dependencias: una línea.'),
            Snip(sk + 'SKILL.md', 'command -v gh az glab jq cloc', 2, 1, 'stack', 'The only environment probe. <code>cloc</code> is checked here and referenced nowhere else except as "without cloc" in evidence-map.md.',
                 'El único sondeo de entorno. <code>cloc</code> se revisa aquí y no se referencia en ningún otro lado, salvo como "without cloc" en evidence-map.md.'),
            Html('<h3 id="cost">' + t('Cost profile — where the tokens go', 'Perfil de costo — a dónde se van los tokens') + '</h3>', '### Cost profile — where the tokens go\n'),
            *cost_blocks,
            H3('Decision D-2 — the default output set', 'Decisión D-2 — el conjunto de salidas por defecto'),
            Table([('Option', 'Opción'), ('Writes', 'Escribe'), ('Right when', 'Conviene cuando')], [
                [('<b>Full (today)</b>', '<b>Completo (hoy)</b>'), ('JSON + bilingual HTML + MD mirror + prompt files', 'JSON + HTML bilingüe + espejo MD + archivos de prompt'),
                 ('The report goes to a mixed EN/ES audience and is committed for review', 'El reporte va a una audiencia mixta EN/ES y se versiona para revisión')],
                [('<b>Lean</b>', '<b>Lean</b>'), ('JSON + one-language HTML; mirror and prompt files on request', 'JSON + HTML en un idioma; espejo y prompts bajo pedido'),
                 ('You are the only reader — which is what you said (interview Q10)', 'Eres el único lector — que es lo que dijiste (entrevista P10)')],
                [('<b>Delta-lite</b>', '<b>Delta-lite</b>'), ('JSON + a one-page changes HTML', 'JSON + un HTML de cambios de una página'),
                 ('Re-running weekly on a repo whose baseline already exists', 'Se vuelve a correr cada semana sobre un repo que ya tiene baseline')],
            ]),
            P('Not asked in the interview and worth one line from you before ' + X('P-11') + ': do you read the Spanish side, and do you use the Markdown mirror when the report is not committed?',
              'No se preguntó en la entrevista y vale una línea tuya antes de ' + X('P-11') + ': ¿lees el lado en español, y usas el espejo Markdown cuando el reporte no se versiona?'),
        ],
        prompts=['P-11'],
        note=('One prompt: policy first, because it is half a day and needs no new code. The mechanism is P-10 in Architecture.',
              'Un prompt: primero la política, porque es medio día y no requiere código nuevo. El mecanismo es P-10 en Arquitectura.'))

    # =====================================================================  VIOL
    vrows = []
    for f in FINDINGS:
        if f[1] != 'viol':
            continue
        locs = '<br>'.join(f'<code>{e(l)}</code>' for l in f[6])
        vrows.append([f'<b>{f[0]}</b>', (f[4], f[5]), locs, sev_pill(f[2]), conf(f[3]), PMAP[f[9][0]][3], xs(f[9])])
    pal = dict(dark=dict(panel='#161b22', panel2='#1c2129', ink3='#6e7b8a'),
               light=dict(panel='#f6f8fa', panel2='#eef1f4', ink3='#6d7681', warn='#9a6700', ok='#1a7f37'))
    cl = []
    for th, p_ in pal.items():
        for fg in ('ink3', 'warn', 'ok'):
            if fg in p_:
                cl.append(f'{th:5} --{fg:5} {p_[fg]}  on --panel {ratio(p_[fg], p_["panel"]):.2f}   on --panel2 {ratio(p_[fg], p_["panel2"]):.2f}   (floor 4.50)')
    pj = read('.claude-plugin/plugin.json')[0]
    T['viol'] = dict(
        title=('Violations & Architectural Drift', 'Violaciones y deriva arquitectónica'),
        blocks=[
            P('Nine findings, none high. All nine are the skill disagreeing with itself: a number stated differently in two files, a claim the template does not honour, a standard that moved. '
              'That is the expected failure mode of 3,100 lines of prose with no tests, and all of it is cheap to fix — eight of the nine close inside the first four and a half hours of the roadmap; the ninth (V-05) needs half a day and a decision. '
              'You named no deliberate exceptions in the interview, so everything here is treated as drift.',
              'Nueve hallazgos, ninguno alto. Los nueve son la skill contradiciéndose a sí misma: un número enunciado distinto en dos archivos, una afirmación que la plantilla no cumple, un estándar que se movió. '
              'Es el modo de falla esperable de 3,100 líneas de prosa sin pruebas, y todo es barato de corregir — ocho de los nueve se cierran dentro de las primeras cuatro horas y media del roadmap; el noveno (V-05) requiere medio día y una decisión. '
              'No nombraste excepciones deliberadas en la entrevista, así que todo aquí se trata como deriva.', 'sub'),
            Fig(G.viol_graph, 'Files as nodes; each red or amber edge is a pair of files that disagree, labelled with the finding. Source: the snippets below.',
                'Archivos como nodos; cada arista roja o ámbar es un par de archivos que no coinciden, etiquetada con el hallazgo. Fuente: los snippets de abajo.'),
            Table([('ID', 'ID'), ('Rule broken', 'Regla rota'), ('Location', 'Ubicación'), ('Severity', 'Severidad'), ('Confidence', 'Confianza'), ('Effort', 'Esfuerzo'), ('Prompt', 'Prompt')],
                  vrows, ids=[f[0] for f in FINDINGS if f[1] == 'viol']),
            H3('Evidence', 'Evidencia'),
            Snip(sk + 'SKILL.md', '5–8 maximum', 2, 1, 'V-01', 'First statement: 5–8.', 'Primera afirmación: 5–8.'),
            Snip(sk + 'SKILL.md', 'Keep the total at **8–12**', 0, 2, 'V-01', 'Second statement, 48 lines later in the same step: 8–12.', 'Segunda afirmación, 48 líneas después en el mismo paso: 8–12.'),
            Snip(sk + 'references/interview.md', 'Range is 6 to 20', 2, 0, 'V-01', 'Third statement: 6 to 20, by documentation level. This run asked 11; any of the three numbers could have justified a different count.',
                 'Tercera afirmación: de 6 a 20, según el nivel de documentación. Esta corrida hizo 11; cualquiera de los tres números habría justificado otra cantidad.'),
            Snip(sk + 'SKILL.md', '{{LIMITATIONS_LIST}}', 0, 1, 'V-02', 'The prose names one placeholder…', 'La prosa nombra un placeholder…'),
            Snip(sk + 'assets/report-shell.html', '{{LIMITATIONS_EN}}', 2, 2, 'V-02', '…the shell has two, with different names.', '…el shell tiene dos, con otros nombres.', ['LIMITATIONS_EN', 'LIMITATIONS_ES']),
            Snip(sk + 'references/design-system.md', '## Contrast is non-negotiable', 0, 4, 'V-03', 'The rule.', 'La regla.', ['4.5:1']),
            Raw('contrast, computed with the formula in design-system.md:79–85', 'report-shell.html L33–50', 'V-03', '\n'.join(cl),
                'The shell defaults measured against that rule. <code>--ink3</code> is used 23 times, for captions, table headers and metadata. This report ships corrected values (see footer).',
                'Los valores por defecto del shell medidos contra esa regla. <code>--ink3</code> se usa 23 veces, en leyendas, encabezados de tabla y metadatos. Este reporte usa valores corregidos (ver pie).',
                hl=('ink3',)),
            Snip(sk + 'SKILL.md', 'chrome is already translated', 1, 0, 'V-04', 'The claim.', 'La afirmación.'),
            Snip(sk + 'assets/report-shell.html', '<div>Now</div>', 0, 0, 'V-04', 'The counter-example. Also hardcoded: Copy (L389, L536), Copied (L610), Light / Dark (L324, L578), "depends" (L387).',
                 'El contraejemplo. También fijos en inglés: Copy (L389, L536), Copied (L610), Light / Dark (L324, L578), "depends" (L387).'),
            Snip(sk + 'references/owasp-checklist.md', 'The 2021 list is the current edition', 2, 2, 'V-05',
                 'The file tells the model to check for a newer edition, but the shell heading at L432 hardcodes "(2021)" regardless. Medium confidence only on whether 2025 is formally final — see ' + x('owasp', 'owasp-edition') + '.',
                 'El archivo le pide al modelo revisar si hay edición más nueva, pero el encabezado del shell en L432 fija "(2021)" de todos modos. Confianza media solo sobre si 2025 es formalmente final — ver ' + x('owasp', 'owasp-edition') + '.'),
            Snip(sk + 'references/baseline-diff.md', 'MyTeeBox', 1, 1, 'V-06', 'A note to self inside an instruction file. The second site is the <code>"repo"</code> value at state-schema.md:42.',
                 'Una nota personal dentro de un archivo de instrucciones. El segundo sitio es el valor de <code>"repo"</code> en state-schema.md:42.'),
            Raw('.claude-plugin/plugin.json', 'L1 · tail of the description, then end of file', 'V-07', '…' + pj[pj.rfind('readiness report'):],
                'The file ends here. The description is exactly 500 characters; the frontmatter original is 824. Keys present: <code>name</code>, <code>description</code>.',
                'El archivo termina aquí. La descripción tiene exactamente 500 caracteres; el original del frontmatter tiene 824. Claves presentes: <code>name</code>, <code>description</code>.',
                hl=('project i',)),
            Snip(sk + 'SKILL.md', "isn't a git repo, that's fine", 1, 2, 'V-08', 'Non-git targets are supported…', 'Los objetivos sin git están soportados…'),
            Snip(sk + 'references/evidence-map.md', 'File census without `cloc`', 0, 4, 'V-08',
                 '…but the census is git-only. This run was a non-git target and fell back to <code>find</code> on its own. It also had to ask where <code>reports/</code> should go, since the target is a package you might zip.',
                 '…pero el censo es solo para git. Esta corrida fue sobre un objetivo sin git y recurrió a <code>find</code> por su cuenta. También tuvo que preguntar dónde poner <code>reports/</code>, porque el objetivo es un paquete que podrías comprimir.',
                 ['git ls-files']),
            Snip(sk + 'assets/report-shell.html', 'document.body.innerHTML.match', 0, 1, 'V-09',
                 'The check scans the whole body, including quoted code. Auditing this skill (or any templating repo) trips it; this report splits each quoted token with an empty element to stay clean.',
                 'El chequeo recorre todo el body, incluido el código citado. Auditar esta skill (o cualquier repo con plantillas) lo dispara; este reporte parte cada token citado con un elemento vacío para no activarlo.'),
        ],
        prompts=['P-02', 'P-03', 'P-04', 'P-06'],
        note=('Four prompts cover eight of the nine; V-05 is handled by P-05 in the OWASP tab because it carries a decision. All four depend only on P-01.',
              'Cuatro prompts cubren ocho de los nueve; V-05 lo atiende P-05 en el tab de OWASP porque implica una decisión. Los cuatro dependen solo de P-01.'))

    # =====================================================================  READY
    bars = lambda lang: G.hbars(f'rd-{lang}', lang, [((d[0] + f' · w{d[2]}', d[1] + f' · p{d[2]}'), d[3], 'o' if d[3] >= 70 else ('w' if d[3] >= 40 else 'b'), f'{d[3]}/100 → {d[2] * d[3] / 100:g}') for d in READY_DIMS], '', 100, labw=270)
    rrows = [[(d[0], d[1]), str(d[2]), f'{d[3]}' + prov(d[4]), (d[5], d[6]), ' · '.join(X(i.strip()) for i in d[7].split('·'))] for d in READY_DIMS]
    T['ready'] = dict(
        title=('Release Readiness', 'Preparación para release'),
        score=(READINESS, ('ready for you, not ready to hand to anyone else', 'lista para ti, no lista para entregarla a nadie más'),
               ('<strong>Standard applied:</strong> the release definition you accepted in the interview — complete manifest, reliable natural-language triggering, an eval set of three repos, no project-specific residue, README and version. '
                '<strong>Why that standard:</strong> the skill is stable, heavily used and unpublished; you are the only user and have no dates. So "release" here means <em>the first time someone else installs it</em>, and nothing below blocks you from using it tomorrow. '
                f'<strong>The number:</strong> seven weighted dimensions, scores are judgment except where marked. {READINESS}% is the weighted sum; the arithmetic is in the last column of the chart. '
                'One dimension carries the result: a quarter of the weight rests on your account of real use, which I could not observe. If that were scored on recorded evidence alone it would be near zero and the total would fall to about 34%.',
                '<strong>Estándar aplicado:</strong> la definición de release que aceptaste en la entrevista — manifiesto completo, disparo confiable por lenguaje natural, un set de evals de tres repos, sin residuos de proyecto, README y versión. '
                '<strong>Por qué ese estándar:</strong> la skill es estable, muy usada y no está publicada; eres el único usuario y no hay fechas. Así que "release" aquí significa <em>la primera vez que alguien más la instale</em>, y nada de lo de abajo te impide usarla mañana. '
                f'<strong>El número:</strong> siete dimensiones ponderadas; las calificaciones son juicio salvo donde se indica. {READINESS}% es la suma ponderada; la aritmética está en la última columna de la gráfica. '
                'Una dimensión sostiene el resultado: un cuarto del peso descansa en tu relato de uso real, que no pude observar. Si se calificara solo con evidencia registrada estaría cerca de cero y el total caería a cerca de 34%.')),
        blocks=[
            H3('Dimensions weighed', 'Dimensiones ponderadas'),
            Fig(bars, 'Score per dimension (0–100) and its weighted contribution. Weights sum to 100. All scores are judgment; the first is based on your account.',
                'Calificación por dimensión (0–100) y su contribución ponderada. Los pesos suman 100. Todas las calificaciones son juicio; la primera se basa en tu relato.'),
            Table([('Dimension', 'Dimensión'), ('Weight', 'Peso'), ('Score', 'Calif.'), ('Reasoning', 'Razonamiento'), ('What moves it', 'Qué la mueve')], rrows),
            H3('Your release bar, criterion by criterion', 'Tu definición de release, criterio por criterio'),
            Table([('Criterion', 'Criterio'), ('State', 'Estado'), ('Evidence', 'Evidencia'), ('Closes with', 'Se cierra con')], [
                [('Manifest complete', 'Manifiesto completo'), pill('bad', 'Not met', 'No cumple'), X('V-07'), X('P-02')],
                [('Triggers reliably from plain language', 'Dispara de forma confiable con lenguaje natural'), pill('warn', 'Unmeasured', 'Sin medir'), ('Your account; this run used the slash form' + prov('usr'), 'Tu relato; esta corrida usó la forma slash' + prov('usr')), X('P-12')],
                [('Eval set of ≥ 3 repos passes the self-check', 'Set de evals de ≥ 3 repos pasa el self-check'), pill('bad', 'Not met', 'No cumple'), X('G-02'), X('P-12')],
                [('No project-specific residue', 'Sin residuos de proyecto'), pill('bad', 'Not met', 'No cumple'), X('V-06'), X('P-06')],
                [('README and version', 'README y versión'), pill('bad', 'Not met', 'No cumple'), xs(['G-03', 'V-07']), xs(['P-01', 'P-02'])],
            ]),
            P('Blocking items for a first hand-off: ' + xs(['V-07', 'V-06', 'G-02', 'G-03']) + '. All four sit on Path C in ' + x('paths', 'paths-cards') + '; the first two and G-03 also sit on Path B.',
              'Bloqueantes para una primera entrega: ' + xs(['V-07', 'V-06', 'G-02', 'G-03']) + '. Los cuatro están en la Ruta C en ' + x('paths', 'paths-cards') + '; los dos primeros y G-03 también en la Ruta B.'),
            Raw('find . -type d  (package root)', 'command output', 'G-02', sh("find . -type d | sort"),
                'The whole directory tree. No <code>evals/</code>, <code>tests/</code>, <code>scripts/</code> or <code>.github/</code>. There is no CI config to show because there is no CI.',
                'Todo el árbol de directorios. No hay <code>evals/</code>, <code>tests/</code>, <code>scripts/</code> ni <code>.github/</code>. No hay configuración de CI que mostrar porque no hay CI.'),
            Snip(sk + 'references/baseline-diff.md', 'This has already caused a real failure', 0, 6, 'G-02',
                 'The riskiest path — a delta run mistaking itself for a baseline and renumbering every ID — has already failed once. The fix was more prose. Nothing would detect a recurrence.',
                 'La ruta más riesgosa — una corrida delta que se cree baseline y renumera todos los IDs — ya falló una vez. La corrección fue más prosa. Nada detectaría que vuelva a ocurrir.'),
        ],
        prompts=['P-12'],
        note=('One prompt. It turns the use you already have into fixtures; it needs you to name three repos.',
              'Un prompt. Convierte el uso que ya tienes en fixtures; necesita que nombres tres repos.'))

    # =====================================================================  OWASP
    st_lab = {'ok': ('Pass', 'Pasa'), 'warn': ('At risk', 'En riesgo'), 'bad': ('Fail', 'Falla'), 'na': ('Not assessable', 'No evaluable')}
    orows, oids = [], []
    for o in OWASP:
        fid = o[7]
        act = xs(F[fid][9]) if fid else '—'
        find = (o[4], o[5])
        if o[3] == 'na':
            find = (o[4] + ' <i>To assess: ' + OW_NEED[o[0]][0] + '.</i>', o[5] + ' <i>Para evaluarlo: ' + OW_NEED[o[0]][1] + '.</i>')
        orows.append([f'<b>{fid or o[0]}</b>', (o[1], o[2]), pill(o[3], *st_lab[o[3]]), find, f'<code>{e(o[6])}</code>' if o[6] != '—' else '—', act, conf(o[8]) if o[8] else '—'])
        oids.append(fid)
    strip = lambda lang: G.owasp_strip(lang, sorted([(o[0], o[3]) for o in OWASP]))
    T['owasp'] = dict(
        title=('OWASP Top 10 (2021) Posture', 'Postura OWASP Top 10 (2021)'),
        blocks=[
            P(f'{OW_COUNT["bad"]} Fail, {OW_COUNT["warn"]} At Risk, {OW_COUNT["ok"]} Pass, {OW_COUNT["na"]} Not Assessable. '
              'A prompt-only skill has no server, no database and no auth, so four categories do not apply and are marked as such instead of passed. '
              'The three at-risk items share one shape: the skill reads things it did not write (repo content, a committed JSON) and acts on them with broad tools. '
              'None is urgent while you are the only author and runner. All three become real the day the state file is committed to a repo other people can push to — the future you mentioned.',
              f'{OW_COUNT["bad"]} fallas, {OW_COUNT["warn"]} en riesgo, {OW_COUNT["ok"]} pasan, {OW_COUNT["na"]} no evaluables. '
              'Una skill de solo prompts no tiene servidor, base de datos ni autenticación, así que cuatro categorías no aplican y se marcan así en lugar de darlas por buenas. '
              'Los tres puntos en riesgo comparten una forma: la skill lee cosas que no escribió (contenido del repo, un JSON versionado) y actúa sobre ellas con herramientas amplias. '
              'Ninguno es urgente mientras seas el único autor y ejecutor. Los tres se vuelven reales el día que el archivo de estado se versione en un repo donde otras personas pueden hacer push — el futuro que mencionaste.', 'sub'),
            Fig(strip, 'Status by 2021 category. Source: the table below; grey means the category needs something outside this folder.',
                'Estado por categoría 2021. Fuente: la tabla de abajo; gris significa que la categoría requiere algo fuera de esta carpeta.'),
            Table([('ID', 'ID'), ('Category', 'Categoría'), ('Status', 'Estado'), ('Finding', 'Hallazgo'), ('Evidence', 'Evidencia'), ('Action', 'Acción'), ('Confidence', 'Confianza')], orows, ids=oids),
            H3('Evidence', 'Evidencia'),
            Snip(sk + 'references/state-schema.md', 'On a delta run: execute every verify command', 0, 3, 'F-A08', 'The execution instruction. No inspection step precedes it.', 'La instrucción de ejecución. Ningún paso de inspección la precede.'),
            Snip(sk + 'references/state-schema.md', '**Deterministic and read-only.**', 2, 1, 'F-A08', 'The only safeguard is a rule for whoever <em>writes</em> the command. On a shared repo the writer and the runner are different people.',
                 'La única salvaguarda es una regla para quien <em>escribe</em> el comando. En un repo compartido, quien escribe y quien ejecuta son personas distintas.'),
            Raw("grep -rniE 'escape|untrusted|sanitiz|treat .* as data' skills", 'command output', 'F-A03', sh("grep -rniE 'escape|untrusted|sanitiz|treat .* as data' skills | cut -c1-120") or '(no matches)',
                'No rule exists. The search returns nothing in SKILL.md or any reference.', 'No existe la regla. La búsqueda no devuelve nada en SKILL.md ni en ninguna referencia.'),
            Snip(sk + 'references/tab-depth.md', 'Future&lt;User&gt; signIn', 0, 0, 'F-A03', 'The only signal that repo text should be escaped: an example that happens to use entities.',
                 'La única señal de que el texto del repo debe escaparse: un ejemplo que casualmente usa entidades.'),
            Snip(sk + 'SKILL.md', 'allowed-tools:', 0, 0, 'F-A01', 'The grant.', 'El permiso.'),
            Raw("grep -rn 'WebFetch' skills", 'command output', 'F-A01', fetch_hits, 'The tool is named once in the package: in its own grant. One instruction implies a web lookup without naming a tool — owasp-checklist.md:3–5 asks the model to check for a newer OWASP edition.',
                'La herramienta se nombra una sola vez en el paquete: en su propio permiso. Una instrucción implica una consulta web sin nombrar herramienta — owasp-checklist.md:3–5 le pide al modelo revisar si hay una edición más nueva de OWASP.'),
            Snip(sk + 'INSTALL.md', '`allowed-tools` limits the skill', 0, 4, 'F-A01', 'INSTALL.md already states the limit plainly: read-only is prose, not enforcement.', 'INSTALL.md ya enuncia el límite con claridad: el solo-lectura es prosa, no un control.', ['prose constraint']),
            Html('<h3 id="owasp-edition">' + t('Decision D-3 — finding IDs across OWASP editions', 'Decisión D-3 — IDs de hallazgos entre ediciones de OWASP') + '</h3>', '### Decision D-3 — finding IDs across OWASP editions\n'),
            P('This tab uses the 2021 list because that is what the skill ships. The 2025 list is published; I confirmed the category changes from secondary sources and could not confirm the formal final date against OWASP\'s own release notes ' + conf('med') + '. '
              'Moving matters more than it looks because the numbering changed (Injection is A05 in 2025, Supply Chain is a new A03) and <code>F-A03</code>-style IDs are already stored in the state files of repos you have audited, where IDs are permanent.',
              'Este tab usa la lista 2021 porque es la que trae la skill. La lista 2025 está publicada; confirmé los cambios de categorías con fuentes secundarias y no pude confirmar la fecha formal de la versión final contra las notas de OWASP ' + conf('med') + '. '
              'Migrar importa más de lo que parece porque la numeración cambió (Injection es A05 en 2025, Supply Chain es un A03 nuevo) y los IDs tipo <code>F-A03</code> ya están guardados en los archivos de estado de repos que has auditado, donde los IDs son permanentes.'),
            Table([('Option', 'Opción'), ('Effect on existing state files', 'Efecto en archivos de estado existentes'), ('Trade-off', 'Compromiso')], [
                [('<b>Stay on 2021</b>', '<b>Quedarse en 2021</b>'), ('None', 'Ninguno'), ('Reports cite a superseded list; fix only the false "current edition" sentence', 'Los reportes citan una lista superada; solo se corrige la frase falsa de "edición actual"')],
                [('<b>Edition-qualified IDs</b> (<code>F-25-A05</code>)', '<b>IDs con edición</b> (<code>F-25-A05</code>)'), ('Old IDs stay as issued; new findings use the new form', 'Los IDs viejos quedan como se emitieron; los hallazgos nuevos usan la forma nueva'), ('Two ID shapes coexist in long-lived repos', 'Conviven dos formas de ID en repos de larga vida')],
                [('<b>Dual map</b>', '<b>Mapa dual</b>'), ('Each finding carries both category numbers', 'Cada hallazgo lleva ambos números de categoría'), ('Most faithful, most to maintain', 'La más fiel, la más costosa de mantener')],
            ]),
        ],
        prompts=['P-08', 'P-07', 'P-09', 'P-05'],
        note=('Worst first. P-08 and P-07 are one hour each and are what make committing the state file safe. P-05 waits on decision D-3.',
              'Primero lo peor. P-08 y P-07 son de una hora cada uno y son lo que hace seguro versionar el archivo de estado. P-05 espera la decisión D-3.'))

    # =====================================================================  DELIV
    qrows = [[X(p[0]), (p[6], p[7]), sev_pill(p[2]), p[3], ', '.join(X(d) for d in p[4]) or '—', p[9].capitalize()] for p in PROMPTS]
    T['deliv'] = dict(
        title=('Next Deliverables', 'Próximos entregables'),
        blocks=[
            P('No pull requests, branches or issues to report: the folder is not a git repository and has no remote, so there is nothing for <code>gh</code> to query. '
              'What exists instead is file-date evidence of three states of the skill, and the queue this report creates.',
              'No hay pull requests, ramas ni issues que reportar: la carpeta no es un repositorio git y no tiene remoto, así que <code>gh</code> no tiene qué consultar. '
              'Lo que hay en su lugar es evidencia por fechas de archivo de tres estados de la skill, y la cola que crea este reporte.', 'sub'),
            H3('Open pull requests', 'Pull requests abiertos'),
            Raw('git rev-parse --show-toplevel', 'command output', 'G-03', sh('git rev-parse --show-toplevel 2>&1 | head -1'),
                'Not available — derived from the local filesystem only. <code>gh</code> is installed and authenticated but has no repository to ask about.',
                'No disponible — derivado solo del sistema de archivos local. <code>gh</code> está instalado y autenticado, pero no tiene repositorio que consultar.'),
            Fig(G.timeline, 'The only history available: file modification dates. The zip and the installed copy live in <code>~/.claude/skills/</code>. Reference files in the package show 1980-01-01, the default timestamp of a zip extraction. You said the last update was about four months ago; the installed SKILL.md says 2026-08-31.',
                'El único historial disponible: fechas de modificación de archivos. El zip y la copia instalada viven en <code>~/.claude/skills/</code>. Los archivos de referencia del paquete muestran 1980-01-01, la fecha por defecto de una extracción de zip. Dijiste que la última actualización fue hace unos cuatro meses; el SKILL.md instalado dice 2026-08-31.'),
            H3('Queued work', 'Trabajo en cola'),
            P('You track work nowhere outside these reports (interview Q11), so the prompt list is the queue. No ticket IDs were invented.',
              'No llevas el trabajo en ningún lugar fuera de estos reportes (entrevista P11), así que la lista de prompts es la cola. No se inventaron IDs de tickets.'),
            Table([('Prompt', 'Prompt'), ('Title', 'Título'), ('Severity', 'Severidad'), ('Effort', 'Esfuerzo'), ('Depends on', 'Depende de'), ('Phase', 'Fase')], qrows),
        ], prompts=[], note=None)

    # =====================================================================  PATHS
    PA = ['P-01', 'P-03', 'P-04', 'P-11', 'P-10']
    PB = ['P-01', 'P-03', 'P-04', 'P-02', 'P-06', 'P-09']
    PC = PB + ['P-07', 'P-08', 'P-05', 'P-12']
    tot = {'A': hours(PA), 'B': hours(PB), 'C': hours(PC)}
    ctx['paths'] = {'A': PA, 'B': PB, 'C': PC}
    wk = lambda h: f'{h / 4:.0f}' if h / 4 >= 1.5 else '1–2'
    def card(key, name, ids, gets, costs, when):
        return Card(f'<b>{t("Path", "Ruta")} {key} · {name[0]}</b><br><span class="prompt-meta">{xs(ids)}</span>'
                    f'<p><b>Gets you.</b> {gets[0]}</p><p><b>Costs.</b> {costs[0]}</p><p><b>Right when.</b> {when[0]}</p>',
                    f'<b>Ruta {key} · {name[1]}</b><br><span class="prompt-meta">{xs(ids)}</span>'
                    f'<p><b>Qué obtienes.</b> {gets[1]}</p><p><b>Qué cuesta.</b> {costs[1]}</p><p><b>Conviene cuando.</b> {when[1]}</p>')
    T['paths'] = dict(
        title=('Current Picture & Pathways Forward', 'Situación actual y rutas a seguir'),
        blocks=[
            P('The picture: a stable tool that works for its one user, costs more per run than it needs to, and has never been made safe to change or to share. '
              'Those are three different problems and each has its own path. They share a two-hour start and then compete for the same scarce thing — your hours. '
              'I am not recommending one; which matters most depends on whether the bill or the hand-off arrives first, and only you know that.',
              'La situación: una herramienta estable que le funciona a su único usuario, cuesta más por corrida de lo necesario, y nunca se ha hecho segura de modificar ni de compartir. '
              'Son tres problemas distintos y cada uno tiene su ruta. Comparten un arranque de dos horas y después compiten por lo mismo que escasea — tus horas. '
              'No recomiendo una; cuál importa más depende de si llega primero la cuenta o la entrega, y eso solo tú lo sabes.', 'sub'),
            Fig(lambda lang: G.pathways(lang, tot), 'Three tracks on a shared effort axis. All start with P-01 and P-03 (2h). B and C overlap completely for their first 2.5h after that; A shares only P-04. Bar width is nominal effort; only half-day and larger items are labelled — the cards below list every prompt in order.',
                'Tres pistas sobre un eje de esfuerzo común. Todas empiezan con P-01 y P-03 (2h). B y C se traslapan por completo en sus primeras 2.5h después de eso; A solo comparte P-04. El ancho de barra es el esfuerzo nominal; solo se etiquetan los elementos de medio día o más — las tarjetas de abajo listan cada prompt en orden.',
                'flowchart LR\n  S[P-01 + P-03 · 2h] --> A[Path A · cut the bill: P-11, P-04, P-10 · 23h total]\n  S --> B[Path B · tidy and freeze: P-04, P-02, P-06, P-09 · 4.5h total]\n  S --> C[Path C · team-ready: B + P-07, P-08, P-05, P-12 · 14.5h total]\n  B --> C'),
            Html('<div id="paths-cards"></div>'),
            Grid([
                card('A', ('Cut the bill', 'Bajar la cuenta'), PA,
                     ('The only path that addresses what you actually complained about. P-11 alone (half a day, no code) removes the second language and the two restated output forms when you are the only reader. P-10 then moves rendering and checking out of the model.',
                      'La única ruta que atiende lo que de verdad te molesta. P-11 por sí solo (medio día, sin código) elimina el segundo idioma y las dos formas de salida repetidas cuando eres el único lector. P-10 después saca del modelo el renderizado y los chequeos.'),
                     (f'{tot["A"]:g}h, 16 of them in one item. Adds Python to a prompt-only skill and a content schema to maintain. Leaves the manifest, residue and security items open.',
                      f'{tot["A"]:g}h, 16 de ellas en un solo elemento. Agrega Python a una skill de solo prompts y un esquema de contenido que mantener. Deja abiertos el manifiesto, los residuos y los puntos de seguridad.'),
                     ('You run this often enough that per-run cost dominates, and you are staying personal for the foreseeable future.',
                      'La corres con suficiente frecuencia para que el costo por corrida domine, y seguirás en modo personal en el futuro previsible.')),
                card('B', ('Tidy and freeze', 'Ordenar y congelar'), PB,
                     ('Ten of sixteen gaps closed in 4.5h. The skill stops contradicting itself, gets a history and a version, and the default palette passes its own rule. A good stopping point.',
                      'Diez de dieciséis brechas cerradas en 4.5h. La skill deja de contradecirse, obtiene historial y versión, y la paleta por defecto cumple su propia regla. Un buen punto para detenerse.'),
                     (f'{tot["B"]:g}h. Changes nothing about cost per run.', f'{tot["B"]:g}h. No cambia nada del costo por corrida.'),
                     ('You have one free afternoon and want the cheapest durable improvement.', 'Tienes una tarde libre y quieres la mejora duradera más barata.')),
                card('C', ('Team-ready', 'Lista para equipo'), PC,
                     ('Everything in B, plus the three security items, the OWASP edition, and an eval set. Meets all five criteria of your release bar. After this, committing the skill and its state file to a shared repo is defensible.',
                      'Todo lo de B, más los tres puntos de seguridad, la edición de OWASP y un set de evals. Cumple los cinco criterios de tu definición de release. Después de esto, versionar la skill y su archivo de estado en un repo compartido es defendible.'),
                     (f'{tot["C"]:g}h. Needs two decisions from you (D-3, fixture repos). Does not reduce cost; a team would inherit the current bill.',
                      f'{tot["C"]:g}h. Requiere dos decisiones tuyas (D-3, repos para fixtures). No reduce el costo; un equipo heredaría la cuenta actual.'),
                     ('"Maybe in the future we could have it committed in a repo" turns into a date.', '"Tal vez en el futuro podríamos tenerla en un repo" se convierte en una fecha.')),
            ]),
            H3('Cost of each path', 'Costo de cada ruta'),
            Table([('Path', 'Ruta'), ('Prompts', 'Prompts'), ('Effort', 'Esfuerzo'), ('Calendar at 4h/week', 'Calendario a 4h/semana'), ('Unscoped', 'Sin alcance'), ('Gaps closed', 'Brechas cerradas')], [
                ['A', xs(PA), f'<b>{tot["A"]:g}h</b>', (f'≈{wk(tot["A"])} weeks' + prov('inf'), f'≈{wk(tot["A"])} semanas' + prov('inf')), '0', '9 / 16'],
                ['B', xs(PB), f'<b>{tot["B"]:g}h</b>', (f'{wk(tot["B"])} weeks' + prov('inf'), f'{wk(tot["B"])} semanas' + prov('inf')), '0', '10 / 16'],
                ['C', xs(PC), f'<b>{tot["C"]:g}h</b>', (f'≈{wk(tot["C"])} weeks' + prov('inf'), f'≈{wk(tot["C"])} semanas' + prov('inf')), '0', '14 / 16'],
                [('All twelve', 'Los doce'), '—', f'<b>{hours(PH):g}h</b>', (f'≈{wk(hours(PH))} weeks' + prov('inf'), f'≈{wk(hours(PH))} semanas' + prov('inf')), '0', '16 / 16'],
            ]),
            P('<b>Capacity.</b> You said you work on this alone; you did not say how many hours a week. The calendar column assumes four and scales linearly — at eight hours a week, halve it. With one person there is no parallelism, so the dependency graph does not shorten anything. '
              '<b>What makes them exclusive.</b> Nothing technical: A and C share only three prompts and can run in sequence. They are exclusive over roughly a six-week horizon at four hours a week, because A alone fills it. '
              'B is a subset of C, so choosing B first never wastes work. Choosing A first means the security items stay open while the skill gains a script that executes things — do P-08 before P-10\'s <code>verify.py</code> regardless of path.',
              '<b>Capacidad.</b> Dijiste que trabajas solo en esto; no dijiste cuántas horas a la semana. La columna de calendario asume cuatro y escala de forma lineal — con ocho horas a la semana, divídela a la mitad. Con una sola persona no hay paralelismo, así que el grafo de dependencias no acorta nada. '
              '<b>Qué las hace excluyentes.</b> Nada técnico: A y C comparten solo tres prompts y pueden ir en secuencia. Son excluyentes en un horizonte de unas seis semanas a cuatro horas por semana, porque A sola lo llena. '
              'B es un subconjunto de C, así que elegir B primero nunca desperdicia trabajo. Elegir A primero significa que los puntos de seguridad siguen abiertos mientras la skill gana un script que ejecuta cosas — haz P-08 antes del <code>verify.py</code> de P-10 sin importar la ruta.'),
            P('<b>Blocking items and where they land.</b> ' + xs(['V-07', 'V-06', 'G-03']) + ' close on B and C. ' + X('G-02') + ' closes only on C. ' + xs(['G-01', 'G-04']) + ' close only on A.',
              '<b>Bloqueantes y dónde caen.</b> ' + xs(['V-07', 'V-06', 'G-03']) + ' se cierran en B y C. ' + X('G-02') + ' se cierra solo en C. ' + xs(['G-01', 'G-04']) + ' se cierran solo en A.'),
        ], prompts=[], note=None)

    # =====================================================================  TARGET
    order = ['P-01', 'P-02', 'P-03', 'P-04', 'P-06', 'P-09', 'P-07', 'P-08', 'P-05', 'P-11', 'P-12', 'P-10']
    steps, cum, left = [], 0, 16
    for pid_ in order:
        cum += PH[pid_]; left -= len(PMAP[pid_][8])
        steps.append((pid_, cum, left))
    assert left == 0
    trow = []
    for f in FINDINGS:
        trow.append([X(f[0]), (f[4], f[5]), TARGET[f[0]], xs(f[9])])
    for g in GAPS:
        trow.append([X(g[0]), (g[3], g[4]), TARGET[g[0]], xs(g[8])])
    stated = ['V-07', 'V-06', 'G-02', 'G-03']
    T['target'] = dict(
        title=('The 100% Target', 'La meta del 100%'),
        blocks=[
            P('Sixteen gaps stand between today and a skill with nothing open in this report: nine consistency findings, three security findings, four structural gaps. '
              f'Twelve prompts and {hours(PH):g} nominal hours close all of them. The curve is steep at the start and flat at the end — ten gaps close in the first 4.5 hours, and the last one takes sixteen. '
              'Every row traces to a finding in another tab; nothing here is new scope.',
              'Dieciséis brechas separan el hoy de una skill sin nada abierto en este reporte: nueve hallazgos de consistencia, tres de seguridad, cuatro brechas estructurales. '
              f'Doce prompts y {hours(PH):g} horas nominales las cierran todas. La curva es empinada al inicio y plana al final — diez brechas se cierran en las primeras 4.5 horas, y la última toma dieciséis. '
              'Cada fila se traza a un hallazgo en otro tab; aquí nada es alcance nuevo.', 'sub'),
            Fig(lambda lang: G.burndown(lang, steps, 16), 'Gaps remaining against cumulative effort, in roadmap order. Each step is one prompt landing. Source: the effort bands in the Briefing index.',
                'Brechas restantes contra esfuerzo acumulado, en el orden del roadmap. Cada escalón es un prompt que aterriza. Fuente: las bandas de esfuerzo del índice del Briefing.'),
            H3('Two bars', 'Dos metas'),
            Table([('Bar', 'Meta'), ('Requires', 'Requiere'), ('Effort', 'Esfuerzo'), ('What changes between them', 'Qué cambia entre ellas')], [
                [('<b>The bar you stated</b> (five criteria)', '<b>La meta que definiste</b> (cinco criterios)'), xs(stated) + ' → ' + xs(['P-01', 'P-02', 'P-06', 'P-12']), f'{hours(["P-01", "P-02", "P-06", "P-12"]):g}h',
                 ('Makes the skill hand-off-able by your own definition. Leaves cost, contradictions and the security items untouched.', 'Hace la skill entregable según tu propia definición. No toca el costo, las contradicciones ni los puntos de seguridad.')],
                [('<b>Everything in this report</b>', '<b>Todo lo de este reporte</b>'), ('all 16', 'las 16'), f'{hours(PH):g}h',
                 ('Adds internal consistency, the three security rules, the OWASP edition, the cost policy and the scripts layer. Your bar does not mention cost; your interview does.', 'Agrega consistencia interna, las tres reglas de seguridad, la edición de OWASP, la política de costo y la capa de scripts. Tu definición no menciona costo; tu entrevista sí.')],
            ]),
            H3('Gap by gap', 'Brecha por brecha'),
            Table([('Traces to', 'Se traza a'), ('Current state', 'Estado actual'), ('Target state', 'Estado objetivo'), ('Prompt', 'Prompt')], trow),
        ], prompts=[], note=None)

    # =====================================================================  DOCS
    T['docs'] = dict(
        title=('Usage & Documentation', 'Uso y documentación'),
        blocks=[
            P('The skill documents how to run an audit in great detail and documents itself hardly at all. INSTALL.md is good and candid. '
              'There is no README, changelog, license or version, and nothing explains how to change the skill safely — which files own which rule, and how to tell whether an edit broke something.',
              'La skill documenta con mucho detalle cómo correr una auditoría y casi no se documenta a sí misma. INSTALL.md es bueno y franco. '
              'No hay README, changelog, licencia ni versión, y nada explica cómo modificar la skill con seguridad — qué archivo es dueño de qué regla, y cómo saber si una edición rompió algo.', 'sub'),
            H3('Orientation — where to start', 'Orientación — por dónde empezar'),
            Fig(G.orientation, 'Reading order for someone about to edit the skill. The remaining five references are leaf rules and can be read when needed.',
                'Orden de lectura para quien va a editar la skill. Las cinco referencias restantes son reglas hoja y pueden leerse cuando hagan falta.'),
            H3('Commands', 'Comandos'),
            Table([('Purpose', 'Propósito'), ('Command', 'Comando'), ('Verified', 'Verificado')], [
                [('Run on the current directory', 'Correr sobre el directorio actual'), '<code>/repo-command-center</code>', pill('ok', 'this run', 'esta corrida')],
                [('Run on a path, skip interview', 'Correr sobre una ruta, sin entrevista'), '<code>/repo-command-center [path] [--skip-interview]</code>', pill('na', 'not run', 'no se corrió')],
                [('Plain-language trigger', 'Disparo por lenguaje natural'), ('"what state is this project in?"', '"what state is this project in?"'), pill('warn', 'your account', 'tu relato')],
                [('Confirm installed copy matches', 'Confirmar que la copia instalada coincide'), '<code>diff -rq skills/repo-command-center ~/.claude/skills/repo-command-center</code>', pill('ok', 'no output', 'sin salida')],
                [('Validate manifest', 'Validar manifiesto'), '<code>jq . .claude-plugin/plugin.json</code>', pill('ok', 'parses', 'parsea')],
                [('Personal install', 'Instalación personal'), '<code>cp -r repo-command-center ~/.claude/skills/</code>', pill('na', 'not run', 'no se corrió')],
                [('Test · build · deploy', 'Pruebas · build · deploy'), ('none exist', 'no existen'), '—'],
            ]),
            Snip(sk + 'INSTALL.md', '**Personal (every repo on your machine):**', 0, 13, 'docs',
                 'The install targets, as written. Both assume a folder named <code>repo-command-center</code> in the current directory; from this package the source path is <code>skills/repo-command-center</code>.',
                 'Los destinos de instalación, tal como están escritos. Ambos asumen una carpeta llamada <code>repo-command-center</code> en el directorio actual; desde este paquete la ruta fuente es <code>skills/repo-command-center</code>.',
                 ['cp -r repo-command-center']),
            P('Configuration: no environment variables. Two arguments (<code>path</code>, <code>--skip-interview</code>), documented in the body and deliberately absent from frontmatter. '
              'Three claims in INSTALL.md about other surfaces — that <code>~/.claude/skills</code> is not loaded in cloud sessions, that the upload schema rejects unknown keys, that the description cap is about 1,536 characters — were not verified in this run.',
              'Configuración: sin variables de entorno. Dos argumentos (<code>path</code>, <code>--skip-interview</code>), documentados en el cuerpo y deliberadamente ausentes del frontmatter. '
              'Tres afirmaciones de INSTALL.md sobre otras superficies — que <code>~/.claude/skills</code> no se carga en sesiones en la nube, que el esquema de carga rechaza claves desconocidas, que el tope de la descripción es de unos 1,536 caracteres — no se verificaron en esta corrida.'),
            H3('What should exist and does not', 'Lo que debería existir y no existe'),
            Table([('Document', 'Documento'), ('Why', 'Por qué'), ('Prompt', 'Prompt')], [
                ['README.md', ('The package root has no entry point for a human; INSTALL.md sits two folders down', 'La raíz del paquete no tiene punto de entrada para una persona; INSTALL.md está dos carpetas abajo'), X('P-02')],
                ['CHANGELOG.md + version', ('The prose refers to earlier versions that cannot be named', 'La prosa se refiere a versiones anteriores que no se pueden nombrar'), X('P-01')],
                ['LICENSE', ('Required before anyone else may use it; your choice to make', 'Requerida antes de que alguien más pueda usarla; la decisión es tuya'), X('P-02')],
                [('Rule ownership map', 'Mapa de propiedad de reglas'), ('Which file owns each number, so restatements stop drifting (' + X('V-01') + ')', 'Qué archivo es dueño de cada número, para que las repeticiones dejen de derivar (' + X('V-01') + ')'), X('P-03')],
                ['evals/README', ('How to tell an edit did not break a run', 'Cómo saber que una edición no rompió una corrida'), X('P-12')],
            ]),
        ], prompts=[], note=None)

    # =====================================================================  ROAD
    phase_ids = {ph: [p[0] for p in PROMPTS if p[9] == ph] for ph in ('now', 'next', 'later')}
    T['road'] = dict(
        title=('Roadmap', 'Hoja de ruta'),
        blocks=[
            P('No dates, because you have none. Sequencing only: hygiene first because it is cheap and everything else edits the same files; rules and policy next; the two items that create new directories last. '
              'This is the neutral order. Path A in Pathways pulls P-11 and P-10 forward.',
              'Sin fechas, porque no tienes. Solo secuencia: primero la higiene porque es barata y todo lo demás edita los mismos archivos; después reglas y política; al final los dos elementos que crean directorios nuevos. '
              'Este es el orden neutro. La Ruta A en Rutas adelanta P-11 y P-10.', 'sub'),
            Fig(G.gantt, 'Prompts by phase. Bar length is the effort band, not calendar time. Dashed arrows are dependencies: P-01 gates everything; P-03 gates P-11; P-03 and P-04 gate P-10.',
                'Prompts por fase. El largo de la barra es la banda de esfuerzo, no tiempo de calendario. Las flechas punteadas son dependencias: P-01 condiciona todo; P-03 condiciona P-11; P-03 y P-04 condicionan P-10.',
                'flowchart LR\n  P01[P-01] --> P02[P-02] & P03[P-03] & P04[P-04] & P06[P-06] & P09[P-09] & P07[P-07] & P08[P-08] & P05[P-05] & P12[P-12]\n  P03 --> P11[P-11]\n  P03 --> P10[P-10]\n  P04 --> P10'),
            H3('Effort totals', 'Totales de esfuerzo'),
            Table([('Phase', 'Fase'), ('Prompts', 'Prompts'), ('Count', 'Cantidad'), ('Effort', 'Esfuerzo'), ('Unscoped', 'Sin alcance')], [
                ['Now', xs(phase_ids['now']), str(len(phase_ids['now'])), f'{hours(phase_ids["now"]):g}h', '0'],
                ['Next', xs(phase_ids['next']), str(len(phase_ids['next'])), f'{hours(phase_ids["next"]):g}h', '0'],
                ['Later', xs(phase_ids['later']), str(len(phase_ids['later'])), f'{hours(phase_ids["later"]):g}h', '0'],
                [('<b>Total</b>', '<b>Total</b>'), '', '12', f'<b>{hours(PH):g}h</b>', '0'],
            ]),
            P('<b>Critical path:</b> P-01 → P-03 → P-04 → P-10, 19 of the 34.5 hours. <b>Why this order:</b> P-01 goes first because every later prompt needs a diff to be reviewable and an undo to be safe. '
              'P-03 and P-04 precede P-10 so the scripts encode the corrected rules and palette instead of the current ones. P-08 sits in Next, ahead of P-10, so that a script which executes stored commands is never written before the rule that constrains them. '
              'Bands are nominal (15m, 1h, 4h, 16h); P-10 is the least certain and depends on decision D-1.',
              '<b>Ruta crítica:</b> P-01 → P-03 → P-04 → P-10, 19 de las 34.5 horas. <b>Por qué este orden:</b> P-01 va primero porque cada prompt posterior necesita un diff para poder revisarse y un deshacer para ser seguro. '
              'P-03 y P-04 preceden a P-10 para que los scripts codifiquen las reglas y la paleta corregidas y no las actuales. P-08 está en Next, antes de P-10, para que nunca se escriba un script que ejecuta comandos guardados antes de la regla que los restringe. '
              'Las bandas son nominales (15m, 1h, 4h, 16h); P-10 es la menos cierta y depende de la decisión D-1.'),
        ], prompts=[], note=None)
    ctx['phase_ids'] = phase_ids

    # =====================================================================  DIST
    models = [('Personal copy (today)', 'Copia personal (hoy)'), ('Personal, from git', 'Personal, desde git'), ('Committed per repo', 'Versionada por repo'), ('Private plugin', 'Plugin privado')]
    crit = [('Fits how you use it', 'Encaja con tu uso'), ('Updates propagate', 'Propagación de cambios'), ('History and recovery', 'Historial y recuperación'),
            ('Safe with untrusted state', 'Segura con estado no confiable'), ('Cheap to set up', 'Barata de montar'), ('Reaches other surfaces', 'Alcanza otras superficies')]
    scores = [[5, 2, 1, 5, 5, 1], [5, 4, 5, 5, 4, 1], [2, 2, 4, 2, 3, 4], [3, 5, 5, 3, 2, 3]]
    T['dist'] = dict(
        title=('Distribution Model', 'Modelo de distribución'),
        blocks=[
            P('You said: personal only, perhaps committed to a repo later. The package in front of me is a third thing — a plugin wrapper — that neither of those needs. '
              'So the real question is not which marketplace, but which copy is the source and how the others are derived from it. Four models scored against six criteria; scores are judgment, and the reasoning for each is in the table.',
              'Dijiste: solo personal, quizá versionada en un repo más adelante. El paquete que tengo enfrente es una tercera cosa — una envoltura de plugin — que ninguna de esas dos necesita. '
              'Así que la pregunta real no es qué marketplace, sino cuál copia es la fuente y cómo se derivan las demás. Cuatro modelos calificados contra seis criterios; las calificaciones son juicio, y el razonamiento de cada una está en la tabla.', 'sub'),
            Fig(lambda lang: G.matrix(lang, models, crit, scores), 'Score 1–5 per cell, higher is better; darker is higher. Unweighted totals. Green outline marks the highest total. All scores are inferred.',
                'Calificación 1–5 por celda, más alto es mejor; más oscuro es más alto. Totales sin ponderar. El contorno verde marca el total más alto. Todas las calificaciones son inferidas.'),
            Table([('Model', 'Modelo'), ('Fit', 'Encaje'), ('Evidence for', 'Evidencia a favor'), ('Evidence against', 'Evidencia en contra')], [
                [('<b>Personal copy</b><br><code>~/.claude/skills/</code>', '<b>Copia personal</b><br><code>~/.claude/skills/</code>'), ('What you do now', 'Lo que haces hoy'),
                 ('Works; invoked from it in this session. Author and runner are the same person, so ' + X('F-A08') + ' has no attacker.', 'Funciona; se invocó desde ahí en esta sesión. Autor y ejecutor son la misma persona, así que ' + X('F-A08') + ' no tiene atacante.'),
                 ('Two copies synced by hand, a stale zip beside them, no history (' + X('G-03') + ').', 'Dos copias sincronizadas a mano, un zip viejo junto a ellas, sin historial (' + X('G-03') + ').')],
                [('<b>Personal, from git</b>', '<b>Personal, desde git</b>'), ('Same use, one source', 'Mismo uso, una sola fuente'),
                 ('One hour (' + X('P-01') + '). Keeps everything that works and adds undo, diff and a version to stamp on reports.', 'Una hora (' + X('P-01') + '). Conserva todo lo que funciona y agrega deshacer, diff y una versión para sellar los reportes.'),
                 ('Still one machine unless you add a remote. Does nothing for other surfaces.', 'Sigue siendo una sola máquina a menos que agregues un remoto. No hace nada por otras superficies.')],
                [('<b>Committed per repo</b><br><code>.claude/skills/</code>', '<b>Versionada por repo</b><br><code>.claude/skills/</code>'), ('Your "maybe later"', 'Tu "quizá después"'),
                 ('INSTALL.md argues for it: reproducible for whoever runs it next, visible to cloud sessions.', 'INSTALL.md lo defiende: reproducible para quien la corra después, visible para sesiones en la nube.'),
                 ('153 KB copied into every audited repo, each copy drifting separately. Makes ' + xs(['F-A08', 'F-A03']) + ' real. Hands a team today\'s token bill (' + X('G-04') + ').',
                  '153 KB copiados en cada repo auditado, cada copia derivando por su lado. Vuelve reales ' + xs(['F-A08', 'F-A03']) + '. Le entrega a un equipo la cuenta de tokens de hoy (' + X('G-04') + ').')],
                [('<b>Private plugin</b>', '<b>Plugin privado</b>'), ('What this folder is shaped for', 'Para lo que está armada esta carpeta'),
                 ('The wrapper already exists. One source, versioned updates for several people.', 'La envoltura ya existe. Una sola fuente, actualizaciones versionadas para varias personas.'),
                 ('Manifest is incomplete (' + X('V-07') + '). Needs a marketplace repo to exist. Overhead with one user.', 'El manifiesto está incompleto (' + X('V-07') + '). Requiere que exista un repo de marketplace. Sobrecarga con un solo usuario.')],
            ]),
            Html('<h3 id="dist-rec">' + t('Recommendation', 'Recomendación') + '</h3>', '### Recommendation\n'),
            Card('<b>Stay personal; make this folder a git repository and derive the installed copy from it.</b> ' + conf('med') +
                 '<p>It scores highest, costs an hour, and is a prerequisite for both of the other futures. Nothing about your current use justifies more.</p>'
                 '<p><b>Decision D-4 — how the installed copy is derived.</b> (a) keep copying by hand and run the <code>diff -rq</code> check; (b) replace the installed folder with a symlink to <code>skills/repo-command-center</code> in the repo; '
                 '(c) install this folder as a local plugin and delete the loose copy. (b) removes the second copy entirely and is my default; (c) is the one to choose only if you expect a second user. I have not tested how your harness resolves a symlinked skill directory — check once before relying on it.</p>'
                 '<p><b>Gap to the ambition you named.</b> Committing to a repo is blocked by ' + xs(['P-08', 'P-07']) + ' (two hours) on safety and by ' + X('P-11') + ' on cost. It is not blocked by the scripts layer.</p>'
                 '<p><b>This changes if:</b> a second person starts using it → go to the plugin model and finish ' + X('P-02') + ' and ' + X('P-12') + ' first. '
                 'A team asks for the report in their repo\'s workflow → commit per repo, after Path C. You need it in cloud sessions → INSTALL.md says only the per-repo and upload forms are loaded there; verify that claim first.</p>'
                 '<p>Also delete <code>~/.claude/skills/repo-command-center copy.zip</code> once the repo exists; it is an older, smaller snapshot sitting inside the skills directory.</p>',
                 '<b>Quédate en personal; convierte esta carpeta en un repositorio git y deriva de ahí la copia instalada.</b> ' + conf('med') +
                 '<p>Es la que más puntúa, cuesta una hora y es prerrequisito de los otros dos futuros. Nada de tu uso actual justifica más.</p>'
                 '<p><b>Decisión D-4 — cómo se deriva la copia instalada.</b> (a) seguir copiando a mano y correr el chequeo <code>diff -rq</code>; (b) sustituir la carpeta instalada por un symlink a <code>skills/repo-command-center</code> en el repo; '
                 '(c) instalar esta carpeta como plugin local y borrar la copia suelta. (b) elimina por completo la segunda copia y es mi opción por defecto; (c) conviene solo si esperas un segundo usuario. No probé cómo resuelve tu harness un directorio de skill enlazado por symlink — revísalo una vez antes de depender de ello.</p>'
                 '<p><b>Brecha hacia la ambición que nombraste.</b> Versionarla en un repo está bloqueado por ' + xs(['P-08', 'P-07']) + ' (dos horas) en seguridad y por ' + X('P-11') + ' en costo. No está bloqueado por la capa de scripts.</p>'
                 '<p><b>Esto cambia si:</b> una segunda persona empieza a usarla → pasa al modelo de plugin y termina antes ' + X('P-02') + ' y ' + X('P-12') + '. '
                 'Un equipo pide el reporte dentro del flujo de su repo → versiona por repo, después de la Ruta C. La necesitas en sesiones en la nube → INSTALL.md dice que ahí solo se cargan las formas por repo y por carga; verifica primero esa afirmación.</p>'
                 '<p>Además, borra <code>~/.claude/skills/repo-command-center copy.zip</code> cuando exista el repo; es una instantánea más vieja y más pequeña dentro del directorio de skills.</p>'),
        ], prompts=[], note=None)

    return T
