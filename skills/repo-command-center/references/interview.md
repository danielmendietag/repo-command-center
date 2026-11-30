# The Context Interview

Read at the start of Step 2, after the evidence sweep. This is the difference
between a linter with good typography and an actual consulting engagement.

## Why this is the highest-leverage step

A repo is a partial artifact. It shows you what was built; it does not show
you what it was supposed to be, what it talks to, who maintains it, or whether
anyone still cares. Two repos with identical code can warrant opposite
recommendations depending on whether one is a discarded PoC and the other is
about to carry payroll.

Every question here exists because getting it wrong produces a confidently
wrong report.

## Structure of the interview

**Open with what you found.** Three to five lines summarizing stack, platform,
shape, and maturity. This does two jobs: it lets the user correct a wrong
premise before you build on it, and it proves you read the code, which changes
how much effort they put into answering.

**Then ask, batched, with defaults.** Every question carries your inferred
answer so the user can accept rather than compose. `[default: X]` on each.

**Budget depends on how well the repo documents itself.** See the next
section — a repo with a good CLAUDE.md answers half the interview by itself,
while an undocumented one needs substantially more asking. Range is 6 to 20.

**Ask in two rounds when the count is high.** Round one is what blocks the
report: lifecycle, capacity, dates, intent. Round two goes deeper and is
explicitly optional — offer it, say what each answer would sharpen, and
proceed with defaults if they decline. A single wall of eighteen questions
gets skipped; eight followed by "want to go deeper on five more?" gets
answered.

## Calibrate the interview to the repo's documentation

Run this before choosing questions:

```bash
ls CLAUDE.md AGENTS.md README.md CONTRIBUTING.md ARCHITECTURE.md 2>/dev/null
find . -path ./node_modules -prune -o \( -name 'adr*' -o -path '*docs*' \) -print | head -20
wc -l README.md CLAUDE.md 2>/dev/null
```

Then place the repo on this scale, because it changes both how much you ask
and what you're asking *for*:

### Well-documented — CLAUDE.md or equivalent with real conventions

The docs answer stack, layout, commands, and house rules. **Ask fewer
questions (6–8), and spend them on two things the docs cannot give you:**

1. **The world outside the repo** — capacity, dates, consumers, ownership.
   Documentation almost never covers these.
2. **Whether the docs are still true.** Written conventions drift from code,
   and a rule nobody follows is worse than no rule: the report would generate
   violations against a standard the team silently abandoned. Where the sweep
   found the code contradicting a documented rule, ask directly — *"CLAUDE.md
   says colors go through the themes package; there are 116 literals outside
   it. Is the rule still live, being migrated to, or abandoned?"* Three very
   different reports follow from those three answers.

Never assume a documented rule is enforced, and never assume an undocumented
practice is accidental.

### Partially documented — README only, or docs that stop at setup

The common case. **Ask 10–14.** The README usually covers what it is and how
to run it, and covers nothing about intent, boundaries, or standards. Draw
from the architecture-intent bank in full, since none of it is written down.

### Undocumented — no README of substance, no conventions, no ADRs

**Ask 14–20, in two rounds.** Everything the report needs about intent must
come from the user, because the code shows what happened and never why.
Prioritize:

- What the project is for, in their words, and who uses it
- Whether the current structure was designed or accreted
- Which parts they consider stable versus provisional
- Which parts they'd rewrite given the chance — fastest route to the real
  problems, and it often surfaces things static analysis would rank low
- Who else works in it, and what they'd need to know on day one
- Anything load-bearing that would surprise a newcomer

Also flag the absence itself. An undocumented repo with more than one
contributor is a finding — bus factor, onboarding cost, and no shared
definition of correct — and it belongs in the report regardless of how clean
the code is.

**Offer to fix it.** For undocumented repos, offer to generate the missing
CLAUDE.md / README / ARCHITECTURE.md as a deliverable alongside the report.
You will have just assembled precisely the understanding those files need, and
it's the cheapest durable improvement available — it also makes every future
run of this skill cheaper and more accurate.

**Never ask what the sweep answered.** Asking someone their test framework
when `jest.config.js` is sitting in the root destroys confidence in the whole
exercise. If you're unsure whether the sweep settled something, look again
before asking.

---

## Universal bank — ask on every repo

These five apply regardless of type and generally displace anything below.

1. **Team capacity.** How many developers, and how much of their time is on
   this? Converts every effort estimate into calendar time. Without it the
   Roadmap is sequencing dressed as scheduling.
2. **Lifecycle stage.** Production / pre-launch / active development / PoC /
   maintenance / abandoned-but-revived. The single highest-variance answer in
   the interview — see the calibration table below.
3. **Hard external dates.** Beta, submission, demo, contract deadline, audit.
   Reframes readiness from "how good is this" to "what's cuttable".
4. **Where work is tracked.** Jira / ADO / GitHub Issues / Linear / nothing.
   Lets prompts reference real ticket IDs rather than a parallel P-NN universe
   someone reconciles by hand.
5. **Report audience.** Architecture forum / sprint team / client / exec /
   yourself. Changes the weight and register of the decision tabs.

### Lifecycle calibration

The same finding means different things at different stages. Apply this before
writing severities:

| Stage | What matters | What to soften | What to sharpen |
|---|---|---|---|
| **PoC / spike** | Does it prove the thing? Is the learning captured? | Coverage, docs, structure, CI | Whether it's accidentally becoming production; hardcoded creds that will outlive it |
| **Pre-launch** | Blocking defects, release mechanics | Long-horizon refactors | Security, store/deploy gates, crash visibility |
| **Production** | Regression risk, operability, security | Aesthetic refactors | Coverage on changed paths, monitoring, incident readiness |
| **Maintenance** | Dependency and runtime EOL | New architecture | Supply chain, CVEs, bus factor |
| **Revived** | What rotted while it sat | Original design debates | Build reproducibility, dependency drift, dead integrations |

Never apply production standards to a PoC. A report that tells someone their
two-week spike has inadequate test coverage is technically true and completely
useless — and it teaches them to ignore the next report.

---

## Frontend / client repos

The defining gap: **a frontend is half a system, and the other half is not in
this repo.** You cannot assess error handling, auth correctness, or data
integrity without knowing what it talks to. Ask.

1. **Which backends does this consume?** Names, ownership, and whether you can
   see their contracts (OpenAPI, GraphQL schema, protobuf). If a spec exists
   and is reachable, ask for the path — contract drift between client models
   and server schema is one of the most valuable findings available, and it is
   invisible from the client alone.
2. **Who owns those services?** Same team / another team / third party /
   vendor. Determines whether "fix the API" is a viable recommendation or a
   six-week negotiation.
3. **Is there a design system or component library?** In-repo, separate
   package, or external (MUI, shadcn, Fluent)? Deviation from an intended
   system is only a violation if the system was intended.
4. **Rendering and hosting model.** SPA / SSR / SSG / hybrid, and where it's
   served. Drives the security posture entirely — CSP, token storage, and
   secret exposure work differently in each.
5. **Browser and accessibility targets.** Any WCAG obligation? Public-sector
   and enterprise buyers frequently impose one that the code doesn't mention.
6. **State management intent.** If you see three approaches in the tree, was
   that a migration in progress or an accident? Changes a violation into a
   known transition.

## Backend / API / service repos

1. **Who consumes this, and how many of them?** Internal only, partner, or
   public. Determines whether breaking changes are cheap or catastrophic, and
   whether versioning gaps are a finding.
2. **Is the contract published?** OpenAPI/gRPC/AsyncAPI committed and current,
   or drifted from the implementation? Check the spec against the routes.
3. **What does *this* depend on?** Databases, queues, caches, third-party
   APIs, other internal services. Ask for the ones not visible in config.
4. **SLA / traffic profile.** Requests per second, latency budget, uptime
   commitment. Without it, performance findings have no threshold to fail.
5. **Data sensitivity.** PII, PHI, PCI, financial. Escalates the entire OWASP
   tab and changes which findings are critical rather than moderate.
6. **Deployment topology.** Single instance, autoscaled, multi-region, k8s.
   Statelessness violations only matter if you actually run more than one.
7. **Auth model.** Who issues tokens, what validates them, is there a gateway
   in front? Frequently the gateway does work the service appears to skip.

## Mobile repos

1. **Distribution today.** Stores / TestFlight / Firebase / internal MDM /
   nothing yet.
2. **Minimum supported OS versions**, and whether that's a product decision
   or drift.
3. **Backend ownership** — same questions as frontend, above.
4. **Offline expectations.** Fully offline, cached-read, online-only? Sync and
   conflict handling are only defects against a stated expectation.
5. **Store account and signing custody.** Who holds the certificates? A
   one-person bus factor here is a real finding and never visible in code.

## Libraries / SDKs / packages

1. **Who consumes it**, and can you see their call sites? Breaking-change cost
   is entirely a function of this.
2. **Versioning contract.** SemVer strictly, or best-effort?
3. **Public API surface** — intended, versus what's actually exported. Over-
   exported internals are the most common finding here.
4. **Support window** for older majors.

## Infrastructure / IaC repos

1. **What does this provision, and is it actually deployed?** Drift between
   committed IaC and live infrastructure is the central question, and you
   cannot see it from the repo.
2. **State backend and locking.** Where does state live, who can write it?
3. **Environment parity.** Do dev/staging/prod share modules or diverge?
4. **Secret management.** Vault, cloud KMS, or committed and hoped for.
5. **Blast radius controls.** Who can apply, is there review, is destroy gated?

## Data / ML repos

1. **Data sources and their sensitivity**, plus residency constraints.
2. **Training/serving split** — is this training code, inference, or both?
3. **Reproducibility.** Are data versions, seeds, and environments pinned?
4. **Model governance.** Evaluation gates, drift monitoring, rollback path.

## Monorepos

1. **Intended package boundaries** — which packages are meant to be
   independently extractable and which are deliberately coupled? Cycles are
   only violations against an intended acyclic graph.
2. **Shared vs owned.** Which packages have a single owning team?
3. **Release model.** Fixed lockstep versioning or independent?
4. **Which workspaces are live** versus parked or vestigial. Analyzing a dead
   package as if it ships wastes a section of the report.

---

## Architecture and pattern intent — ask when the sweep is ambiguous

Drift is only measurable against intent, and intent is frequently unwritten.

1. **Was an architecture chosen deliberately?** Clean/hexagonal/layered/MVC/
   vertical-slice, or did it accrete? "It accreted" is a perfectly good answer
   and changes the report from *violations* to *observed structure*.
2. **Are there written rules?** CLAUDE.md, CONTRIBUTING, ADRs, a wiki. Ask for
   the path if it's outside the repo — team conventions living in Confluence
   are invisible to the sweep and are exactly what prompts must respect.
3. **Known deliberate exceptions.** Every codebase has a place where the rule
   was broken on purpose. Reporting those as findings is how a report loses
   its reader.
4. **In-flight migrations.** Half-migrated code looks identical to
   inconsistent code from the outside. Only the team can tell you which it is.

## Adjacent repositories

Ask when the repo is clearly one piece of a larger system:

1. **What other repos belong to this system?** Names and roles.
2. **Should something exist that doesn't?** A frontend with no BFF, a service
   with no IaC repo, a platform with no shared component library — structural
   absences are findings, but only after confirming they aren't just elsewhere.
3. **Shared code today** — duplicated, published package, git submodule, or
   copy-paste?

Where the answer reveals a missing repo or a structural gap, that belongs in
Pathways as a platform-level recommendation, distinct from in-repo findings.

---

## Round two — the deepening bank

Ask these when the repo is thinly documented, when round one revealed
ambiguity, or when the user opts into going deeper. Select, don't recite.

**Origin and history**
- How old is this, and how many hands have been through it?
- Was there a rewrite or major migration? What was left half-done?
- What's here because it was right, versus because it was fast?

**Boundaries and ownership**
- Which parts do you consider stable enough that changing them needs a good
  reason?
- Which parts is nobody comfortable touching, and why?
- Is any of this code owned by someone who has left?

**Quality bar**
- What would make you refuse to merge a PR here?
- Where has this broken in production, and what did you learn?
- Is there anything you know is wrong that you've consciously accepted?

**Operational reality**
- How does this get deployed, and by whom?
- What happens when it breaks at 2am — who finds out, and how?
- What's the rollback story?

**Constraints you can't see**
- Any regulatory, contractual, or client-imposed requirement?
- Any technology you're required to use, or forbidden from using?
- Any hard dependency on a team, vendor, or system outside your control?

**Direction**
- If this repo is still alive in two years, what will have changed about it?
- What would you build differently starting today?
- Is there work already planned that I should sequence around rather than
  duplicate?

The last question in each cluster tends to produce the most report-changing
answers, because it asks for judgment rather than fact.

## Handling refusal

If the user says "just generate it" or answers nothing:

- Proceed. Do not re-ask or nag.
- Set the header banner noting the report was built without context.
- Assume the **most conservative** lifecycle stage consistent with the
  evidence — a repo with CI, releases, and users is production even if
  unconfirmed. Under-calling maturity produces harsh, useless findings.
- Mark every affected claim `inferred`, and put the questions you would have
  asked into the limitations block, so the reader knows exactly which
  conclusions are load-bearing on guesses.

A partial answer is normal — three of eight is common. Use what you get and
mark the rest.
