# repo-command-center

A [Claude Code](https://claude.com/claude-code) skill that audits a repository and keeps a
**durable record** of what it found — then proves, run after run, whether the fixes landed.

Most audit tools hand you a snapshot. This one writes down every finding together with a
command that shows whether it still holds, so the next run can answer *"did we actually fix
that?"* by executing something instead of re-reading prose.

![The rendered command-center report](docs/report-architecture.png)

## What you get

| | |
|---|---|
| **A record** | `reports/rcc-state.json` — findings, structural gaps and implementation prompts with permanent IDs, each finding carrying a deterministic verify command |
| **A brief** | A one-screen summary in the terminal: what is open, what closed, what regressed, what to do next |
| **A report, on request** | One self-contained HTML file: architecture, tech stack, violations, readiness, OWASP Top 10, pathways, roadmap, distribution. Light and dark, English and Spanish, no network dependencies |
| **A watch** | A cheap re-check that re-runs the verify commands and reads only the files that changed |
| **A fix loop** | An agent does one prompt in a git worktree; the finding's own verify command decides whether it is done |

## How it works

```mermaid
flowchart LR
    A[Audit<br/>sweep · interview · judge] --> S[(rcc-state.json<br/>the record)]
    A --> C[(rcc-content.json<br/>per-tab blocks)]
    S --> B[Brief]
    S --> R[Render]
    C --> R
    R --> H[HTML · Markdown · prompt files]
    S --> W[Watch<br/>re-run verify commands]
    W --> S
    S --> F[Fix P-NN<br/>worktree + acceptance test]
    F -->|one commit on a branch| G[your review]
```

The model does the judgment — reading the repo, asking what the repo can't tell it, deciding
what matters. Scripts do everything mechanical: rendering, checking, running verify commands.
The model never retypes source code into a report, never hand-writes a diagram, and never
checks its own markup by reading it.

Three ideas hold the design together:

- **Evidence before judgment.** Sweep first, ask only what the sweep couldn't answer, then
  judge — and write the reasoning down. Every score carries its "why this number"; every claim
  is marked observed, inferred, or supplied by you.
- **IDs are permanent.** `V-03` is the same violation in every report. Nothing is renumbered,
  so a ticket that cites `P-07` stays valid.
- **Verify commands, not opinions.** Status comes from a command's output. A finding is done
  when its command says so, and it is reported as a regression if the command starts failing
  again.

![Findings with their verify commands](docs/report-findings.png)

## Install

Requires Claude Code, Python 3 (standard library only), and git for watch and fix.

**Personal — every repo on your machine**

```bash
git clone https://github.com/danielmendietag/repo-command-center.git
cp -r repo-command-center/skills/repo-command-center ~/.claude/skills/
```

**Project — committed, shared with a team**

```bash
cp -r repo-command-center/skills/repo-command-center .claude/skills/
git add .claude/skills/repo-command-center
```

Start a new session and type `/repo` — `repo-command-center` should autocomplete.
[`INSTALL.md`](skills/repo-command-center/INSTALL.md) covers the trade-offs between the two and
the other surfaces.

## Use

```
/repo-command-center [path]              audit — baseline if no record exists, delta if one does
/repo-command-center render [flags]      render the existing record: --lang en|es|both  --md  --prompts
/repo-command-center watch [path]        re-run verify commands; read only what changed
/repo-command-center fix P-NN            do one prompt in a worktree; verify is the acceptance test
```

Plain language works too: *"what state is this project in?"*, *"did the fixes land?"*,
*"are we ready to ship?"*

A run with no flags writes the record and prints the brief:

```
my-service · 2026-11-29 · commit 4f2a91c · skill 2.0.0
readiness 61% (+7 since 2026-11-01) · criticals 1 · OWASP 2025: 1 fail, 3 at risk
items: 9 open · 5 done · 0 unchecked
  closed since last check: V-02, V-06, P-03
  REGRESSED: V-04

top open (of 9):
  F-25-A01 critical  Admin routes have no authorization check  → P-01
  V-04     high      Raw SQL concatenation in reporting queries  → P-05, open 3 runs
  ...
next, unblocked:
  P-01   ~1h         Add authorization to the admin controller
```

*(Illustrative output.)* The HTML report, Spanish, the Markdown mirror and the per-prompt
files are produced only when you ask, because a themed dashboard nobody opens is the most
expensive thing a run can write.

### The scripts on their own

Everything mechanical is runnable without the model:

```bash
S=skills/repo-command-center/scripts
python3 $S/rcc_brief.py  --state reports/rcc-state.json
python3 $S/rcc_verify.py --state reports/rcc-state.json --dry-run
python3 $S/rcc_watch.py  --state reports/rcc-state.json
python3 $S/rcc_render.py --state reports/rcc-state.json --content reports/rcc-content-DATE.json \
                         --root . --lang both --md --prompts
python3 $S/rcc_check.py  --state reports/rcc-state.json --html reports/<repo>-command-center-DATE.html
```

## Safety

An auditor reads things it did not write and holds a shell. These properties are enforced in
code, not requested in a prompt:

- **Stored commands are untrusted.** The state file is meant to be committed, so on a shared
  repo someone else chose what it says. Every verify command must pass an allowlist — read-only
  programs, one pipeline, no substitution, no redirection, paths inside the repo — before it
  runs. A rejected command is never executed; it is reported as a finding.
- **Repo text is data.** Everything from the audited repository is escaped before it enters a
  report. Files that look like secrets (`.env`, keys, certificates) are refused as snippet
  sources.
- **Fix is fenced.** It refuses on a non-git target, a dirty tree, unmet dependencies, or a
  finding that no longer reproduces. It commits to a branch in a separate worktree and never
  pushes, merges, or opens a pull request.
- **Self-contained output.** The HTML has inline CSS and JS, no CDN, no fonts, no network
  calls. It opens offline from `file://`.

The audit and watch modes are read-only by instruction; that part is not mechanically
enforced, and your harness's permission settings remain the real boundary.

## Layout

```
.claude-plugin/plugin.json       plugin manifest
skills/repo-command-center/
  SKILL.md                       entry point: the four modes
  INSTALL.md                     where to place it, per surface
  references/                    rule files, loaded when a step names them
  assets/report-shell.html       the self-contained HTML template
  scripts/                       rcc_render · rcc_check · rcc_verify · rcc_watch · rcc_fix · rcc_brief
evals/                           script tests and fixtures (not shipped with a personal install)
docs/                            README images
```

## Development

```bash
python3 evals/test_scripts.py
```

The tests cover the verify allowlist (including that hostile commands are not executed),
escaping of untrusted input, rendering and checking a fixture in each language, and the state
checker catching a broken record. See [`evals/README.md`](evals/README.md).

When changing the skill: a rule or a number lives in **one** file and the others point to it;
every reference named in `SKILL.md` must exist; the shell stays a single self-contained file;
colours in markup come from CSS variables only.

## Status and limits

Version 2.0.0 — see [`CHANGELOG.md`](CHANGELOG.md).

- The scripts are tested against a fixture. A full model-driven audit with version 2 has not
  been recorded yet, so the cost reduction it was designed for is not measured.
- Two of the three planned eval fixtures (one mobile repo, one service) are still placeholders.
- Behaviour on surfaces without a shell, and as an installed plugin, has not been exercised.
- OWASP assessment is static. Categories that need runtime or infrastructure access are
  reported as *Not Assessable*, with what it would take to assess them.

### Roadmap

- Parallel sweep agents with narrow briefs, and a pass that tries to refute each finding before
  it is recorded.
- Memory across repos: conventions, accepted exceptions and past outcomes as priors; a
  portfolio view over many state files.
- An interactive report: ask why a score is what it is; change capacity and watch the roadmap
  recompute.

## License

No license has been chosen yet. Until one is added, this is not licensed for use by others.
