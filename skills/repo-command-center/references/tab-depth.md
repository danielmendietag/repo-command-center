# Tab Depth Requirements

> **How this is applied in v2.** Each requirement below is met with blocks in the content file: snippets by path and line range, tables, figures by kind. HTML and SVG shown below illustrate
> what the renderer emits; you do not write them. See `content-schema.md`.

Read during Step 3, before writing any tab. This is the contract for what
"complete" means. A tab that meets its minimum is finished; one that doesn't
is a stub with good typography.

## The standard

Every tab carries, at minimum:

1. A **summary paragraph** stating the headline in plain language.
2. Its **required visual** (see `diagrams.md`).
3. Its **required evidence** — real code, real config, real command output,
   in `.code` blocks with file paths and line numbers.
4. A **structured body** — the tables or cards listed below.
5. An **actions block**, unless there is genuinely nothing to act on.

The evidence requirement is the one most often skipped and the one that most
separates this from a generic assessment. **Every tab shows code.** A reader
should be able to verify any claim without leaving the report — and if you
cannot produce the snippet, you probably cannot support the claim.

## Code snippets: how

Snippets are not decoration. Each one is the specific lines that prove a
specific claim. Rules:

- **Real content only.** Copy from the file. Never paraphrase code, never
  reconstruct from memory, never write illustrative pseudo-code and present it
  as the repo's.
- **Tight windows.** 5–20 lines. If the claim needs 60 lines, the claim is too
  broad — split it.
- **Line numbers preserved**, and the filename in the header, so a reader can
  open it.
- **Mark the relevant lines** with `.hl` rather than making the reader hunt.
- **Never include secrets.** If the finding is a committed credential, show
  the surrounding line with the value redacted (`apiKey: "AIza••••••••"`) and
  say where it is. A report that reproduces the secret has widened the leak —
  and these get emailed.
- **Diffs for proposed changes.** `.del` rows for what's there, `.add` rows
  for what replaces it. A before/after diff communicates a fix faster than a
  paragraph describing it.
- **Caption every block** with what it proves.

```html
<div class="code">
  <div class="code-hd">
    <span class="fname">lib/features/auth/auth_repository.dart</span>
    <span class="loc">L88–96</span>
    <span class="tagline">V-02</span>
    <button class="copy" type="button">Copy</button>
  </div>
  <pre><span class="row"><span class="ln">88</span>  Future&lt;User&gt; signIn(...) async {</span><span class="row hl"><span class="ln">89</span>    final db = FirebaseFirestore.instance;</span></pre>
  <div class="cap">Infrastructure reached directly from the feature layer.</div>
</div>
```

---

## Per-tab minimums

### 1 · Architecture
- Topology diagram, layer diagram, **2–3 sequence diagrams**
- Table: every module/package — role, owner, dependency count, LOC
- Entry points named with file paths
- **Snippets:** the composition root / DI wiring; one boundary crossing that
  proves the pattern holds; one that proves it doesn't
- Named pattern verdict with the evidence that led there, and confidence
- Where the repo is one piece of a larger system: what the other pieces are
  and what's missing (from the interview)
- **Structural gaps** — see below. Required section, not optional.

#### Structural gaps: what should exist and doesn't

A finding is not only "this code is wrong." It is also "this codebase is
missing a piece its own architecture implies." Those are frequently the most
consequential recommendations in the report, and they are the easiest to miss,
because nothing in the tree points at an absence.

Ask, for the pattern the repo is following:

| If the repo is | Look for the absence of |
|---|---|
| A package-per-domain monorepo | Shared cross-cutting packages: logging/observability, error handling, analytics, feature flags, config. If every feature package reimplements or ignores these, that's a structural gap |
| Layered / Clean | A missing layer — no application layer, no domain layer, mappers absent so DTOs leak to UI |
| Multi-app platform | A shared UI kit, a shared auth package, a BFF |
| A service | Missing health/readiness endpoints, no migration mechanism, no IaC repo |
| A frontend | No API client layer, no error boundary, no BFF where the API is chatty |

Render each gap as: what's missing · what evidence implies it should exist ·
what it costs to keep not having it · the prompt that creates it.

**Cross-cutting concerns get named explicitly.** Observability, error
handling, configuration, feature flags, and analytics either have a home in
the architecture or they don't. If crash reporting is being added, say where
it lives — a shared `monitoring` package that feature packages can depend on,
or the app shell only. That placement is an architectural decision with real
consequences for reuse, and it belongs in this tab as a decision with
alternatives, not buried in the constraints line of a single prompt.

Where the interview named a platform ambition (a second app, extraction of a
package, a new product line), assess every structural gap against it. "This
works today, and blocks the thing you said you want" is exactly the sentence
this tab exists to produce.

### 2 · Tech Stack
- Runtime topology diagram
- Table per tier (runtime, framework, data, infra, CI, test): package,
  current version, latest, gap, EOL status
- **Consumed services table** — every backend, third-party API, and managed
  service this repo talks to: what it is, who owns it, whether a contract
  exists, and whether the client models match it. On a frontend or mobile repo
  this is often the most valuable table in the report
- **Snippets:** dependency manifest highlights; version pins that are stale or
  conflicting; one client/contract mismatch if present
- Anomalies: duplicate libraries doing the same job, root pollution,
  unpinned transitive risk

### 3 · Violations
- Dependency graph with offending edges highlighted
- Table: ID, rule, location, severity, confidence, effort, linked prompt
- **Snippets for every violation of High severity or above.** A high-severity
  claim with no code shown is an assertion
- Cluster repeated instances into one entry stating how many sites
- Explicitly separate *deliberate exceptions* (from the interview) from
  *drift*. Reporting a known, intentional exception as a violation is how a
  report loses its reader

### 4 · Readiness
- Weighted dimension chart
- Table: dimension, weight, score, reasoning, what moves it
- Explicit statement of what standard is being applied and **why that standard**
  — a PoC and a production service do not share a bar (see `interview.md`)
- **Snippets:** the CI config that does or doesn't gate; the test that covers
  the riskiest path, or the absence of one

### 5 · OWASP
- Status strip
- One row per category: status, finding, evidence location, action, confidence
- **Snippets for every Fail and At Risk** — the vulnerable line, redacted
  where needed
- For each `Not Assessable`, state what access would be needed to assess it.
  That converts a gap into a next step

### 6 · Deliverables
- Branch/PR timeline
- Table: PR number, title, author, age, review state, CI status, conflict risk
- Queued work by label/milestone
- Where API access is unavailable, say so and show what local git gave you
- **Snippets:** relevant CI workflow triggers

### 7 · Store Governance (mobile)
- Release/signing flow diagram
- Two tables: **Blocking** and **Governance**
- **Snippets:** the manifest/plist keys in question, permission declarations
  against their usage sites, signing config
- Bus-factor findings — where signing custody sits — are a real finding and
  never visible in code alone

### 8 · Pathways
- Decision diagram
- 2–3 paths, each as a card: sequence of prompts, what it gets you, what it
  costs, when it's right
- Per-path effort total in hours **and** calendar time given team capacity
- Explicit statement of what makes the paths mutually exclusive, and over what
  horizon
- No single recommendation. The reader owns the decision

### 9 · 100% Target
- Gap burn-down
- Table: gap, current state, target state, traces-to (**live cross-link**),
  prompt
- Separate the bar the user stated from any higher bar, and say what changes
  between them
- Nothing here may be new scope. Every row traces to a finding elsewhere
- Include **structural gaps** from tab 1 — a missing observability package or
  absent application layer is part of the target state, and omitting it makes
  the target look reachable when it isn't

### 10 · Usage & Docs
- Orientation map — the files a new engineer reads, in order
- Setup, run, test, build, deploy: **verified commands only.** Mark anything
  you could not verify
- Environment variables and config, with which are required
- Gap list: what documentation should exist and doesn't
- **Snippets:** the actual scripts/targets from package.json, Makefile, melos

### 11 · Roadmap
- Gantt with dependency arrows
- Effort totals per phase
- Sequencing rationale — why this order, what's on the critical path
- Dates only if supplied; otherwise Now/Next/Later

### 12 · Distribution
- Scoring matrix
- Per model: fit, evidence for, evidence against — grounded in this codebase
- Recommendation with reasoning and the conditions that would change it
- Where an ambition was named in the interview, assess the gap to it
  specifically

### 13 · Integrations
- Table: platform, detected integrations, gaps, recommendation, effort
- **Snippets:** workflow files, service connections, app manifests
- Only platforms the repo actually touches

### 14 · Repo Briefing
- The briefing block (stack, layout, conventions, commands, house rules)
- Prompt index: ID, title, tab (linked), severity, effort, depends-on, status
- Path to the prompts folder

---

## Completeness: every finding is traceable end to end

The report fails if a recommendation appears in one tab and nowhere else. A
reader who sees a finding in Violations and cannot find what to do about it,
or a prompt in the Briefing index with no visible source, has been handed a
puzzle.

Before finishing, verify each of these holds:

| Every… | must appear in… |
|---|---|
| Finding (V-nn, F-nn) | its home tab, with a snippet, and a linked prompt (or an explicit note that it's accepted/won't-fix) |
| Prompt (P-nn) | its home tab, the Roadmap phases, the Briefing index |
| Blocking item | the Readiness reasoning and at least one Pathway |
| Structural gap | Architecture, the 100% Target, and a prompt |
| Path | an effort total and a named set of prompt IDs |

Anything that fails these is either incomplete or shouldn't be in the report.
Two acceptable exceptions, both of which must be stated rather than silent: an
unscoped item awaiting a scoping session, and a finding deliberately accepted
by the team (from the interview).

**No orphan constraints.** If a prompt's constraint encodes a decision with
architectural consequences — where a cross-cutting concern lives, which
package owns a capability, whether something is app-scoped or shared — that
decision belongs in the relevant tab as a decision, with its alternatives.
Prompt constraints are for executing a decision, never for making one where
the reader can't see it.

## Calibrating to repo size

A 200-file service and a 4,000-file monorepo do not warrant the same volume.
Scale the **quantity** of findings, not the depth of each: fewer violations
listed on a small repo, but each still with a snippet, a location, and a
prompt. Never pad to hit a minimum — three real findings beat eight where five
are filler, and filler is what teaches people to stop reading these.

If a tab genuinely has nothing to say — no integrations, no store, no PRs —
say so in one line and move on. An honest empty tab is fine; a padded one is
not.
