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

## Status

Version 2 is under construction; see `CHANGELOG.md`. Version 1.0.0 is tagged `v1.0.0`.
No license has been chosen yet, so this is not licensed for use by others.
