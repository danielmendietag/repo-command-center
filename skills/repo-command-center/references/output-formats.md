# Output Formats

Read during Step 4. The report is not one artifact; it's a record plus one or
more renderings of it.

## Default: the record and the brief

A run with no flags writes `reports/rcc-state.json` and
`reports/rcc-content-<date>.json` and prints the brief. Everything else in
this table is produced by `scripts/rcc_render.py` when asked for — on the
audit (`--html`, `--lang`, `--md`, `--prompts`) or later with `render`. The
reader is usually one person who wants to know what is wrong; a themed
dashboard nobody opens is the most expensive thing a run can produce.

The full set:

| File | Purpose | Audience |
|---|---|---|
| `reports/rcc-state.json` | The record. Canonical, cumulative, committed. | The next run; tooling |
| `reports/<repo>-command-center-<date>.html` | The presentation. Self-contained, offline, themed. | Stakeholders, forums, clients |
| `reports/<repo>-command-center-<date>.md` | The reviewable version. | PRs, git diff, terminal, tickets |
| `reports/<repo>-prompts/P-NN-*.md` | Executable units. | Developers, coding agents |

They are not redundant. The JSON is what the next run reads; the HTML is what
a person is shown; the Markdown is what survives code review and `git diff`.

## Why Markdown alongside HTML

HTML is the right stakeholder artifact and the wrong engineering one. It
renders beautifully and diffs atrociously — a 300KB single-line-ish document
produces a meaningless diff, can't be reviewed in a PR, can't be grepped
usefully, and can't be read over SSH.

The Markdown mirror fixes exactly that. Same content, same IDs, same
structure, no styling. Commit both: `git diff` on the `.md` shows precisely
what changed between two audits, which is the review artifact a team actually
uses.

Markdown mirror rules:

- One `##` per tab, in the same order as the HTML.
- Same IDs throughout, so `P-07` in the Markdown is `P-07` in the HTML.
- Diagrams: a short prose description plus a Mermaid block. Mermaid renders on
  GitHub and degrades to readable text elsewhere. Do not attempt ASCII art.
- Code snippets as fenced blocks with the file path on the line above.
- Tables as pipe tables.
- Front-matter with repo, date, commit, readiness, and counts.

## When HTML is not the right primary format

HTML is the default, not a requirement. Reach for something else when:

| Situation | Better format |
|---|---|
| Report is for a PR or code review | Markdown only; skip HTML |
| Very large repo (report would exceed ~500KB) | Split HTML per tab into `reports/<repo>/` with an index page |
| Recurring audit across many repos | JSON per repo + one aggregate HTML dashboard reading all of them |
| Executive or forum, print-first | HTML, then export to PDF via the print stylesheet |
| Content must live in Confluence/Notion | Markdown; paste or import |
| Findings must become tickets | Markdown prompts + the JSON, which maps 1:1 to issue creation |

Ask in the interview when the audience suggests any of these. Generating a
themed HTML dashboard for someone who needs Jira tickets is wasted effort.

## Cross-repo aggregation

Because `rcc-state.json` has a fixed schema, several repos' state files can be
read together — portfolio readiness, findings by severity across teams,
which repos share the same unresolved category. That's the strongest argument
for the JSON being canonical, and it's what makes this usable for consulting
across many repositories rather than one.

If the user has multiple analyzed repos and asks for a portfolio view, read
each `rcc-state.json` and render a single comparison page. Do not re-analyze
the repos to do this; the state files are sufficient and re-analysis would
produce inconsistent snapshots.

## Self-check before delivering

`scripts/rcc_check.py` enforces all of this and exits non-zero on a failure;
run it instead of reading markup. On the state file it also checks that IDs
are unique and never reused, every verify command is inside the allowlist,
every open finding reaches a prompt, and no dependency cycle exists. On the
HTML it adds contrast in both themes and the traceability matrix. The list
is here so you know what a failure means:

1. **Every rail button has a matching panel `id`**, and vice versa.
2. **Every `a.xref` href resolves** — the tab exists, and the anchor exists.
3. **No duplicate `id` attributes.** Duplicates silently break anchor
   navigation and are the most common cause of a link that "does nothing".
4. **Every `details.prompt` has an `id`** matching its displayed ID.
5. **Every `{{PLACEHOLDER}}` is gone.** A leftover placeholder in delivered
   output is the most visible possible defect.
6. **Both languages present** for every `.l` block, and every `<t>` has both
   attributes.
7. **No unescaped markup from the target.** Inside `.code pre`, table cells
   and SVG text, every `<`, `>` and `&` that originated in the audited repo is
   an entity. Untrusted text in a page with inline script is the one defect
   here that is a security problem, not a cosmetic one.

The shell ships a runtime self-check that reports failures as a small badge in
the corner. It is a safety net, not a substitute — run the checks while
generating, because a badge that says "4 broken links" still means the reader
found them before you did.
