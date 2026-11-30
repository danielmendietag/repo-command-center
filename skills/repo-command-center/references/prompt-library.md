# Implementation Prompts

> **How this is applied in v2.** Prompt bodies and the briefing live in `rcc-state.json` (`prompts[].body`, `briefing`); the renderer places each prompt in its tab and writes the per-prompt files. HTML and SVG shown below illustrate
> what the renderer emits; you do not write them. See `content-schema.md`.

Read before writing any tab's actions block. Prompts are **not** a separate
tab — each one lives at the bottom of the tab whose finding it addresses, so
the reader goes from problem to fix without navigating away.

## What makes a generated prompt worth anything

A prompt that says *"fix the SQL injection in UserRepository.cs"* adds nothing
— any competent agent already knows how to parameterize a query. The value you
add is everything the agent **can't see from the prompt alone**: which patterns
this repo already uses, where the boundary it must not cross is, what test
command proves the fix, and what the surrounding code will punish it for
breaking.

So every prompt is a briefing, not a ticket title. If a prompt would work
equally well pasted into any repo on earth, it isn't finished.

## The briefing, written once

Every prompt needs the repo's conventions — stack, layout, layering rules,
test command, house rules from CLAUDE.md or CONTRIBUTING. Repeating that
paragraph inside sixteen prompts bloats the report and buries the part that
differs. Instead:

1. Write it **once** into the Repo Briefing tab (`{{REPO_BRIEFING}}`).
2. Prompts in the HTML start at **Finding** and assume the briefing was
   pasted first. Each actions block carries one line saying so.
3. The **markdown files** in `reports/<repo>-prompts/` inline the briefing in
   full, because those get attached to tickets and opened in isolation.

So the HTML is deduplicated and the files are self-contained. Do not collapse
these into one behaviour.

## Anatomy

Six parts in the HTML (the briefing being the seventh, hoisted out). Keep the
order — it front-loads context before instruction, which is how agents stay
on-scope.

```
### P-07 · Parameterize raw SQL in the reporting queries
**Severity** High · **Effort** ~1h · **Depends on** none · **Source** observed

**Finding.** ReportingRepository.cs:88 and :142 build SQL by string
concatenation from a caller-supplied date range and department filter, then
run it through FromSqlRaw.

**Verify before changing.** Open both call sites and confirm the interpolated
values originate from an HTTP request rather than a constant. If they're
internal constants, the finding is a false positive — say so and stop.

**Task.** Convert both to parameterized queries using FromSqlInterpolated, or
to LINQ if the projection allows it without an N+1.

**Constraints.** Do not change the IReportingRepository signature — three
callers depend on it. Keep the existing return DTOs. No new NuGet packages.

**Done when.** `dotnet build` clean, `dotnet test` green, no raw
concatenation remains in this file, and a regression test covers a
single-quote in the department filter.
```

### Show the code

Where a prompt targets specific lines, put them in the report next to it — a
`.code` block with the current state, and where the fix is mechanical, a diff
showing the proposed replacement. A developer deciding whether to pick up a
prompt should be able to see what they'd be touching without opening the repo.

The prompt body itself stays text (it gets pasted into an agent); the snippet
sits beside it in the tab. Redact secrets in both.

## Placement

Prompts render in an actions block at the end of their source tab:

```
<div class="actions-h">Addressing this — 4 prompts</div>
<p class="actions-note">...one line on what these cover and their order...</p>
<p class="briefing-ref">Each assumes the Repo Briefing tab has been pasted first.</p>
<details class="prompt">...</details>
```

Collapsed by default (`<details>`), so a reader scanning findings isn't
walled off from the next tab by a screen of prompt text. Tabs with no
actionable findings get no actions block — not an empty one.

The Repo Briefing tab holds the shared context plus an index of every prompt
in dependency order, with the tab each one lives in.

## Deriving prompts from each tab

| Source | Prompt shape |
|---|---|
| Violations (tab 3) | One per violation, or one per *cluster* when the same breach repeats — ten identical layering breaches are one refactor, not ten prompts |
| OWASP Fail / At Risk (tab 5) | One per finding. Always include the verify-first step; security false positives cause the most wasted work |
| OWASP Not Assessable | A prompt to *investigate*, not to fix — "determine whether X holds by doing Y" |
| Store blockers (tab 7) | One per blocking item; these are usually config edits with a hard external acceptance test |
| Target gaps (tab 9) | One per gap that isn't already covered above |
| Roadmap items (tab 11) | One per Now/Next item; Later items get a stub with a note that scope isn't defined yet |

Aim for **8–20 prompts**. Below that you're under-serving the findings; above
it you're generating a backlog nobody reads. When a repo has forty violations,
cluster them and say how many instances each prompt covers.

## Ordering and dependencies

Sequence matters more than people expect. Some rules that hold generally:

- **Verification and test scaffolding first.** A refactor prompt run against a
  repo with no tests is a request for silent breakage. If coverage is thin in
  the area a later prompt touches, emit a "add characterization tests for X"
  prompt and mark the refactor as depending on it.
- **Security fixes before feature work**, unless the security fix depends on a
  structural change.
- **Structural/layering fixes before the violations that sit inside them** —
  moving a class and then fixing it separately doubles the diff.
- **Config and dependency updates early**, since they invalidate other work.

Give every prompt an ID (`P-01`…) and a `Depends on` field. Render them
grouped by phase matching the Gantt tab so the two views agree — a roadmap
that disagrees with the prompt order is worse than either alone.

## Calibrating effort

Use rough bands, not hours-precision: `~15m`, `~1h`, `~half day`, `~multi-day`.
You're estimating from a static read of unfamiliar code, and false precision
invites someone to build a sprint plan on it. If a prompt's scope is genuinely
unclear, say `unknown — scope with the team first` and explain what's missing.

### Aggregation

Bands only become useful when they add up, so every band maps to a nominal
figure for arithmetic: `~15m` = 0.25h, `~1h` = 1h, `~half day` = 4h,
`~multi-day` = 16h. Then:

- **Roadmap tab** gets an effort totals table: per phase, the prompt count and
  summed hours.
- **Pathways tab** totals the prompts on each path, so "Path A gets testers in
  two weeks" is arithmetic the reader can check rather than an assertion.
- **Convert to calendar time using the team capacity from the interview.**
  Effort hours divided by available developer-days, with parallelism limited
  by the dependency graph — two prompts that both depend on P-03 cannot start
  before it lands regardless of headcount.

If capacity is unknown, present effort hours only and say explicitly that
calendar conversion needs a team size. Never silently assume one developer;
that assumption is invisible in the output and wrong most of the time.

Sum `unknown`-scoped prompts separately and show the count — a path with three
unscoped items is a different risk profile from one with none, and burying
that in a total hides it.

## Cross-linking

Every prompt anchors: `<details class="prompt" id="P-07">`. Every reference to
a prompt elsewhere in the report is a live link:

```html
<a class="xref" href="#viol:P-07">P-07</a>
```

The `tab:anchor` form switches tab and scrolls (the shell provides the
handler). This runs both ways — findings link to their prompts, and each
prompt's Finding section links back to the tab where the evidence lives.

The Target tab is the worst offender when this is skipped: fourteen rows each
saying "traces to OWASP · A01 · P-06" as dead text, in a tabbed document where
the reader has no other way to get there. Findings also need IDs (`F-A01`,
`V-03`) for this to work.

## Provenance carries through

A prompt built on an inferred finding inherits that uncertainty. Mark the
`Source` field `observed` / `inferred` / `from you`, and for anything not
directly observed, make the verify-first step do real work — the developer
should be able to discover the finding was wrong and abandon the prompt
without having changed anything.

**Confidence is separate from provenance.** "Nine files exceed 700 lines" and
"the core⇄auth cycle blocks the multi-app plan" are both observed, but the
first is a count and the second is an architectural judgment that could be
wrong. Add `<span class="conf med">medium confidence</span>` to judgment
claims — anything about consequence, cause, or what a change will achieve.
Counts, versions, and file contents don't need it; their provenance badge
already says everything.

Low confidence is not a reason to omit a finding. It's a reason to say so and
let the reader weigh it.

## Status across runs

On a delta run (see `baseline-diff.md`), prompts carry status:

```html
<details class="prompt done" id="P-06">
  <summary>... <span class="st done">done</span> ...</summary>
```

Completed prompts stay in place, collapsed and struck through. Don't remove
them — visible progress is most of why someone re-runs this. New prompts get
`<span class="st new">new</span>` and IDs continuing the global sequence.

## What never goes in a prompt

- Instructions to run the fix automatically, or any implication that the
  library is a queue to be executed unattended. These are drafts for a human
  to choose from.
- Credentials, tokens, or connection strings pulled out of the repo — if you
  found a secret, the prompt says "rotate the secret found at file:line",
  never the secret itself.
- Destructive operations without an explicit rollback note (migrations, mass
  renames, history rewrites).
- Invented ticket numbers, sprint names, or assignees.

## Emitting

IDs are global and ordered by dependency across the whole report, not
per-tab — `P-01` through `P-16` regardless of which tab each sits in. That's
what makes the Repo Briefing index meaningful and keeps the ordering rules
above enforceable.

Write each prompt to `reports/<repo-name>-prompts/P-01-short-slug.md` with
the briefing inlined, and mention the folder when delivering the report.
