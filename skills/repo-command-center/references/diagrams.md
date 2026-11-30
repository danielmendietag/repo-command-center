# Diagrams

Read before choosing any figure. You choose a figure `kind` and supply its
data (`content-schema.md` lists the kinds); `scripts/rcc_svg.py` draws it as
inline SVG — no Mermaid, no CDN, no runtime rendering, because the report
must open offline from a file:// URL years from now.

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

Mark any step that crosses a boundary the architecture forbids
(`kind: "bad"`), and where a step is also a finding elsewhere in the report,
say which one in the message text or the caption.

Keep to 8–14 steps; beyond that, split the flow or summarize a segment as one
labelled message.

## Captions

Every figure gets a one-line caption stating what it shows and what evidence
it came from.

## Roadmap dependencies

A roadmap without dependency edges is a list with bars. The Gantt's arrows
are drawn from each prompt's `dependsOn`, so that field is what shows P-04
gating P-05 — fill it in for every real dependency, including one that
crosses phases.

## Honest charts

Axes start at zero and scales are never truncated; the drawer does that. What
stays with you: any score that is judgment rather than measurement is marked
`{inf}`, just as it would be in prose.
