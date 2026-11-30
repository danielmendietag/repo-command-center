# Content File — what you write for the renderer

Read before writing `reports/rcc-content-DATE.json`. The state file holds
*what was found*; the content file holds *how one run presents it*. The
renderer (`scripts/rcc_render.py`) combines the two.

You write structure and judgment. You do not write HTML, SVG, CSS, escaped
entities, or source code copied from the target.

## Strings

Any string is either plain text (English) or `{"en": "...", "es": "..."}`.
Add `es` only when Spanish was asked for; a missing `es` falls back to
English and the renderer reports how many did.

Inline markup — the only markup there is. Everything else is escaped:

| Write | Renders as |
|---|---|
| `` `code` `` | inline code |
| `**bold**` | bold |
| `[[V-03]]` `[[P-07]]` `[[G-01]]` | live link to that item's row or prompt |
| `[[stack:cost]]` | link to an anchor you set with an `h3` `id` in that tab |
| `[[paths]]` | link to a tab |
| `{obs}` `{inf}` `{usr}` | provenance badge: observed / inferred / from the user |
| `{conf:hi}` `{conf:med}` `{conf:lo}` | confidence badge, for judgment claims |
| `{pill:ok:Pass}` (`ok` `warn` `bad` `na`) | status pill |
| a blank line | paragraph break |

A reference to an ID that isn't in the state file fails the render. That is
deliberate: a dead cross-reference is the defect a reader hits first.

## Top level

```json
{
  "schema": 2,
  "platform": "Flutter mobile app",
  "meta": ["Flutter · Dart 3.5", "pre-launch"],
  "purpose": "One paragraph: what this repo is and the state it is in.",
  "limitations": ["**Production config.** Not visible from the repo.", "..."],
  "openPrs": 4,
  "interviewSkipped": false,
  "delta": {"items": [{"label": "Readiness", "from": "61%", "to": "68%", "improved": true, "mark": "▲ 7"}],
            "sub": "vs 2026-08-04 · 23 commits · 5 of 19 prompts landed"},
  "palette": {"source": "Palette: lib/theme/app_colors.dart; accent darkened for light theme.",
              "dark": {"accent": "#4a9eff", "bg": "#0d1117"}, "light": {"accent": "#0860c4"}},
  "generationNote": "Sampled 240 of 3,100 files; see Architecture.",
  "tabs": [ ... ]
}
```

Omit `delta` on a baseline. In `delta.items`, `improved` is about meaning,
not arithmetic: criticals falling is an improvement. Omit `palette` when the
repo has no design system.

Readiness, criticals, violations, coverage, OWASP counts, the commit and the
date come from the last entry in the state file's `runs` — do not repeat them
here.

## Tabs

```json
{"id": "viol", "summary": "Headline in plain language.", "blocks": [ ... ],
 "note": "One line on what this tab's prompts cover and their order."}
```

Tab ids, in order: `arch` `stack` `viol` `ready` `owasp` `deliv` `store`
`paths` `target` `docs` `road` `dist` `integ`. Leave out `store` unless the
repo is mobile and `integ` unless CI or PM tooling was detected — a missing
tab is omitted from the rail; never include an empty one. The Repo Briefing
tab is generated from the state file; do not write it.

Prompts are not blocks. Every prompt in the state file whose `tab` is this
tab's id is rendered in an actions block at the foot of the tab.

`ready` takes one extra field:
`"score": {"label": "ready for beta, not for store", "reasoning": "Standard applied… why this number…"}`.
`owasp` should set `"title"` to name the edition used.

## Blocks

```json
{"type": "p", "text": "..."}
{"type": "h3", "text": "Structural gaps", "id": "gaps"}
{"type": "list", "items": ["...", "..."]}
{"type": "card", "text": "**Verdict.** ... {conf:med}"}
{"type": "cards", "items": ["**Path A · ...**\n\n...", "**Path B · ...**\n\n..."]}
{"type": "table", "head": ["Tier", "Component", "Gap"], "rows": [["Runtime", "`node 18`", "EOL · [[V-04]]"]],
 "ids": ["row-anchor-or-null"]}
```

### Evidence

```json
{"type": "snippet", "file": "lib/features/auth/auth_repository.dart", "start": 88, "end": 96,
 "hl": [89], "tag": "V-02", "caption": "Infrastructure reached directly from the feature layer."}

{"type": "snippet", "file": "pubspec.yaml", "needle": "firebase_core:", "before": 1, "after": 3,
 "tag": "stack", "caption": "..."}

{"type": "output", "title": "git shortlog -sn --all | head -3", "text": "  412  A\n   37  B",
 "tag": "bus factor", "caption": "One contributor wrote 91% of commits."}

{"type": "diff", "title": "android/app/build.gradle", "tag": "P-04",
 "text": "-    targetSdkVersion 33\n+    targetSdkVersion 35", "caption": "Proposed change."}
```

- A **snippet** is a path and a range; the renderer reads the lines from
  disk at render time. Give `start`/`end`, or a `needle` (first line
  containing it) with `before`/`after`. `hl` takes line numbers or
  substrings. Maximum 60 lines — if the claim needs more, split the claim.
  Paths are relative to the repo root; secret-shaped files are refused.
- An **output** is text a command printed during this run. Paste it as it
  was printed; redact any secret before pasting.
- A **diff** is a proposal: lines starting `-` and `+`.
- Every High or Critical finding, and every OWASP Fail or At Risk, gets a
  snippet or an output. A severity with no evidence shown is an assertion.

### Generated from the record

```json
{"type": "auto", "what": "findings"}                 // findings whose tab is this tab
{"type": "auto", "what": "findings", "tab": "owasp"} // or another tab's
{"type": "auto", "what": "gaps"}                     // structural gaps
{"type": "auto", "what": "effort-totals"}            // per phase, summed bands
{"type": "auto", "what": "target", "targets": {"V-03": "Target state in a phrase", "G-01": "..."}}
```

These tables carry the row anchors that `[[V-03]]` links to. Each finding
must appear in exactly one `auto` table — in its home tab.

## Figures

```json
{"type": "figure", "kind": "sequence", "caption": "What it shows and what it was traced from.",
 "mermaid": "optional — used only in the Markdown mirror", "data": { ... }}
```

| `kind` | `data` | Use for |
|---|---|---|
| `graph` | `nodes: [{id, label, sub, col, row, tone, dash}]`, `edges: [{from, to, label, color, dash}]` | Topology, layers, dependency graph with offending edges. You place nodes on a grid (`col`, `row`); edges connect neighbours cleanly |
| `sequence` | `lifelines: [..]`, `messages: [{from, to, text, kind}]` — indices into lifelines; `kind`: `call` `return` `warn` `bad` | The defining flows. Name real classes and methods |
| `bars` | `rows: [{label, value, color, note}]`, `max` | Readiness dimensions, cost, any comparison. Bars start at zero |
| `strip` | `items: [{label, state, sub}]` | OWASP status across categories |
| `matrix` | `columns`, `rows`, `scores[column][row]`, `max`, `totalLabel` | Distribution scoring |
| `timeline` | `points: [{date, label, sub}]` | Branch/PR/file history |
| `gantt` | none — drawn from prompts' `phase`, `effort`, `dependsOn` | Roadmap |
| `burndown` | none — drawn from open items and the prompts that close them | 100% Target |
| `pathways` | `shared: [ids]`, `tracks: [{key, name, prompts: [ids]}]` | Pathways decision diagram |

Colours and tones are names, never hex: `accent` `ok` `warn` `bad` `muted`.

A figure is a claim. Draw what you traced; a `sequence` step you did not
verify gets `kind: "warn"` and a caption that says so, or is left out.

## Minimal example

```json
{"schema": 2, "platform": "REST API", "meta": ["ASP.NET Core 8", "production"],
 "purpose": "Order service for the storefront. Stable; the open risk is auth on the admin routes.",
 "limitations": ["**Gateway.** Auth may be enforced upstream; not visible here."],
 "tabs": [
  {"id": "viol", "summary": "Three findings; one is high.",
   "blocks": [{"type": "auto", "what": "findings"},
              {"type": "snippet", "file": "Api/Controllers/AdminController.cs", "needle": "[HttpDelete", "before": 2, "after": 4,
               "tag": "V-01", "caption": "No `[Authorize]` on a destructive route. {obs}"}],
   "note": "P-01 first; it is an hour and closes the only high."}
 ]}
```
