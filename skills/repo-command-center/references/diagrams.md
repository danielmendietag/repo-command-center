# Diagrams

> **How this is applied in v2.** You choose a figure `kind` and supply its data; `scripts/rcc_svg.py` draws it. HTML and SVG shown below illustrate
> what the renderer emits; you do not write them. See `content-schema.md`.

Read before generating any visual. Every diagram is hand-authored inline SVG —
no Mermaid, no CDN, no runtime rendering, because the report must open offline
from a file:// URL years from now.

## The rule that matters most

A diagram earns its place by showing something a table cannot: **flow,
sequence, direction, or a boundary being crossed**. If the content is a list
of things with attributes, it is a table — drawing it as boxes wastes vertical
space and reader attention.

The corollary: never draw a diagram of something you did not verify. A
sequence diagram is a claim about runtime behaviour, and readers trust
pictures more than prose. Trace the actual call path before drawing it, and if
you can only partially trace it, draw what you traced and mark the rest
`unverified` rather than completing the picture from imagination.

## Minimum coverage

A full report carries **10–14 diagrams**, distributed rather than clustered:

| Tab | Diagram | Type |
|---|---|---|
| Architecture | Module/package topology with dependency edges | Block + edges |
| Architecture | Layer stack showing allowed vs actual import direction | Layered |
| Architecture | **2–3 sequence diagrams** for the repo's defining flows | Sequence |
| Tech Stack | Runtime topology (client → API → stores → third parties) | Block |
| Violations | Dependency graph with offending edges highlighted | Block + edges |
| Readiness | Weighted dimension bars | Chart |
| OWASP | Status strip across all ten categories | Chart |
| Deliverables | PR/branch state relative to trunk | Timeline |
| **Pathways** | **Decision diagram — paths diverging on a timeline** | Timeline |
| **100% Target** | **Gap burn-down** | Chart |
| **Distribution** | **Scoring matrix across models** | Chart |
| **Usage & Docs** | **Orientation map — read these files in this order** | Block |
| Roadmap | Gantt with dependency arrows | Gantt |
| Store (mobile) | Release & signing flow | Block |

## The depth floor

The first version of this skill front-loaded badly: the architecture tab ran
29,000 characters while Pathways — the tab a stakeholder actually opens the
report *for* — ran 5,000 with no visual at all. Diagnosis was deep, decision
was thin. That's backwards for every audience this report has.

So the decision tabs (Pathways, 100% Target, Distribution) each get **at
least one diagram and no less depth than the Violations tab**. If you find
yourself with a rich architecture tab and a thin Pathways tab, the fix is not
to trim architecture — it's that you haven't finished thinking about the
decision yet. Go back and do that work.

Specific shapes that work:

- **Pathways decision diagram** — three horizontal tracks on a shared
  timeline, with the divergence point marked and the prompts on each track
  labelled. Show where they reconverge, if they do.
- **Target burn-down** — gaps remaining against effort, ordered by dependency,
  so the reader sees which few items unblock the most.
- **Distribution matrix** — models as columns, criteria as rows, cells scored.
  The visual makes the shape of the recommendation obvious before the prose
  argues for it.
- **Docs orientation map** — the five to eight files a new engineer should
  read, in order, with what each one establishes. This is often the single
  most-used diagram in the whole report.

## Sequence diagrams — the highest-value addition

Pick the flows that define the product: authentication, the primary user
journey, a payment or sync path, push/notification delivery, offline
reconciliation. Two to three, not eight — choose the ones where a new engineer
would otherwise spend a day tracing call sites.

Trace each one concretely before drawing: entry point → state layer →
use case → repository → data source → external service, and back. Name the
**real classes and methods** from the repo. A sequence diagram naming
`AuthService.signIn()` is worth ten naming "Service".

Structure: lifelines across the top with an alternating band behind each
column, vertical dashed lines down, horizontal arrows for messages numbered
in order, dashed arrows for returns, and a highlighted band for any step that
crosses a boundary the architecture forbids. Where a step is also a finding
elsewhere in the report, mark it and say which tab.

```
<!-- lifeline header -->
<rect x="20" y="16" width="150" height="34" rx="6" fill="var(--panel2)" stroke="var(--line)"/>
<text x="95" y="38" text-anchor="middle" font-size="12" fill="var(--ink)">LoginScreen</text>
<!-- lifeline -->
<line x1="95" y1="50" x2="95" y2="400" stroke="var(--line)" stroke-dasharray="3,4"/>
<!-- message -->
<line x1="95" y1="92" x2="270" y2="92" stroke="var(--accent)" marker-end="url(#ar)"/>
<text x="182" y="86" text-anchor="middle" font-size="10.5" fill="var(--ink2)">1 · signIn(email, pw)</text>
<!-- return -->
<line x1="270" y1="132" x2="95" y2="132" stroke="var(--ink3)" stroke-dasharray="4,3" marker-end="url(#ar)"/>
```

Height: roughly `60 + 40 × steps`. Keep to 8–14 steps; beyond that, split the
flow or summarize a segment as one labelled message.

## Technical constraints

- **Colors come from CSS variables only** — `fill="var(--accent)"`, never a
  hex literal. The palette is derived per-repo (see `design-system.md`), so
  hardcoded hex breaks theming.
- `viewBox` plus `width="100%"` and a `max-width` style; never fixed pixel
  width. These get read on laptops and on phones.
- Define `<marker>` arrowheads once per SVG in `<defs>`; ids must be unique
  across the document, so prefix them per diagram (`seq1-ar`, `dep-ar`).
- Text under 10px is unreadable when printed — 10.5px floor for labels.
- No `<foreignObject>`; it breaks in print and PDF export.
- Every diagram gets a one-line caption below it stating what it shows and
  what evidence it came from.

## Gantt dependency arrows

A roadmap without dependency edges is a list with bars. Draw an arrow from the
end of each blocking task to the start of what it blocks — that's what shows
P-04 gating P-05, which is the information the Gantt exists to convey. Where
a dependency crosses phases, keep the arrow visible rather than dropping it.

## Animation

Motion earns its place by directing attention in sequence — bars growing so
the eye follows the comparison, a sequence diagram's arrows appearing in call
order so the flow reads as a flow. Motion that merely announces that something
loaded is noise, and in a document someone opens weekly it becomes irritating
fast.

The shell handles the mechanics: mark elements and JS attaches an
IntersectionObserver that fires them on scroll and on tab switch.

| Class | Effect | Use on |
|---|---|---|
| `.anim` on `<figure>` | Rise + fade | Every figure |
| `.draw` on a `<path>`/`<line>` | Stroke draws itself | Sequence arrows, dependency edges, flow connectors |
| `.pop` on any SVG node | Fade + rise | Sequence messages, node labels, matrix cells |
| `.grow` on a `<rect>` | Scales from the left | Bar charts, Gantt bars, burn-down |
| `data-i="N"` | Stagger index (×70ms) | Ordering a sequence |

Use `data-i` to make order meaningful: a sequence diagram's messages numbered
1..n get `data-i="1"`..`data-i="n"` so they appear in call order. This is the
one case where animation genuinely teaches something the static image cannot.

Constraints:

- **`prefers-reduced-motion` is honoured** by the shell — verify your diagram
  is fully legible with animation disabled, because for some readers it always
  will be. If a diagram only makes sense animated, it's a broken diagram.
- **Nothing starts hidden without JS.** The shell adds the `.ready` class at
  runtime, so a JS-less render, a print, or a PDF export shows everything at
  rest. Never author an element with `opacity:0` inline.
- **Under 1 second** for any single element; a full stagger under ~2s.
- **Never animate the delta strip or a status pill.** Numbers a reader is
  comparing should be stable the instant they look.

## Charts without a library

Bars: nested `<div>`s with percentage widths, or `<rect>` in SVG. Radar for
readiness dimensions: compute the polygon points from your scores. Status
strips: a row of ten `<rect>`s colored by state. All of it is arithmetic you
do while writing the file — do not ship a chart library.

Keep charts honest: axes start at zero, no truncated scales, and any score
that is judgment rather than measurement gets the `inferred` badge next to it
just as it would in prose.
