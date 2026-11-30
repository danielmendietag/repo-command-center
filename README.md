# repo-command-center

A Claude Code skill that audits a repository and keeps a durable record of what it found.

- **Record first.** Each run writes `reports/rcc-state.json`: findings, prompts, permanent IDs,
  and a deterministic verify command per finding.
- **Report on demand.** The tabbed HTML command center, the Markdown mirror and the prompt files
  are rendered from the record by scripts, not written by the model.
- **Watch.** A cheap run that re-executes the verify commands and reports what closed, regressed
  or appeared.
- **Fix.** An agent executes one prompt in a git worktree; the finding's verify command is the
  acceptance test.

## Layout

```
.claude-plugin/plugin.json
skills/repo-command-center/
  SKILL.md        entry point
  INSTALL.md      where to place it, per surface
  references/     rule files, loaded when a step names them
  assets/         report-shell.html, the self-contained template
  scripts/        Python 3, standard library only
evals/            fixtures and mechanical expectations (not shipped with a personal install)
```

## Use

```
/repo-command-center [path]                                  audit: baseline or delta
/repo-command-center render [--lang en|es|both] [--md] [--prompts]
/repo-command-center watch [path]                            re-run verify commands, read only what changed
/repo-command-center fix P-NN                                one prompt, one worktree, one commit
```

A run with no flags writes the record and prints a one-screen brief. The HTML report, Spanish,
the Markdown mirror and the prompt files are rendered on request.

The scripts also run on their own:

```bash
S=skills/repo-command-center/scripts
python3 $S/rcc_brief.py  --state reports/rcc-state.json
python3 $S/rcc_verify.py --state reports/rcc-state.json --dry-run
python3 $S/rcc_render.py --state reports/rcc-state.json --content reports/rcc-content-DATE.json --root . --lang both --md --prompts
python3 $S/rcc_check.py  --state reports/rcc-state.json --html reports/<repo>-command-center-DATE.html
python3 evals/test_scripts.py
```

Requires Python 3 (standard library only) and git for watch and fix.

## Safety properties that are enforced, not requested

- Stored verify commands pass an allowlist before they run; a rejected command is never executed.
- All text from the audited repo is escaped before it enters a report; secret-shaped files are
  refused as snippet sources.
- `fix` refuses on a non-git target, a dirty tree, unmet dependencies, or a finding that no
  longer reproduces. It commits to a branch in a worktree and never pushes or merges.

## Roadmap

Not built yet:

- Parallel sweep agents with narrow briefs, plus a pass that tries to refute each finding
  before it is recorded.
- Memory across repos: conventions, accepted exceptions and past outcomes as priors; a portfolio
  view over many `rcc-state.json` files.
- An interactive report: ask why a score is what it is, change capacity and see the roadmap
  recompute.
- Two more eval fixtures (one mobile, one service) and a recorded full pass.

## Status

Version 2.0.0. The installed copy in `~/.claude/skills/` is still 1.0.0 until it is switched by
hand. No license has been chosen yet, so this is not licensed for use by others.
