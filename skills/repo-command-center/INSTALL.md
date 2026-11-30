# Installing repo-command-center

This skill is written to run identically in the Claude Code CLI, Cowork, and
claude.ai. Where you put it determines which of those can actually see it.

## The placement decision (read this first)

| Location | Claude Code CLI | Cowork / cloud sessions | Shared with team |
|---|---|---|---|
| `~/.claude/skills/repo-command-center/` | ✅ every repo you open | ❌ **not loaded** | ❌ |
| `<repo>/.claude/skills/repo-command-center/` | ✅ inside that repo | ✅ | ✅ if committed |
| Uploaded `.skill` on claude.ai | — | ✅ | ❌ |

Personal skills under `~/.claude/` are not loaded in Cowork or cloud sessions.
So if you want one skill that works in both places, the project-level path is
the answer — and since this skill audits repos, committing it to the repos it
audits is also the arrangement that keeps the report reproducible for whoever
runs it next.

Many teams do both: personal install for convenience across every checkout,
project install in the repos where the report is part of the workflow.

## Claude Code CLI

**Personal (every repo on your machine):**

```bash
mkdir -p ~/.claude/skills
cp -r repo-command-center ~/.claude/skills/
```

**Project (committed, and visible to Cowork):**

```bash
mkdir -p .claude/skills
cp -r repo-command-center .claude/skills/
git add .claude/skills/repo-command-center && git commit -m "Add repo command center skill"
```

From a packaged `.skill` file (it's a zip):

```bash
unzip repo-command-center.skill -d ~/.claude/skills/
```

Restart the session if it was already running — a newly created top-level
skills directory isn't picked up mid-session. Then type `/repo` and confirm
`repo-command-center` autocompletes. `/status` will show your version if you
need to check feature support.

**Verify both invocation paths.** Run `/repo-command-center` to confirm the
body executes against your working directory, then — in a fresh session —
type something like "what state is this project in?" without the slash. If
Claude doesn't load it on its own, the description isn't matching; that's the
thing to tune, not the body.

## Cowork

Project-level install (above), or upload the `.skill` file. Cowork sees repo
`.claude/skills/` but not your home directory.

## claude.ai

Upload the `.skill` file and click **Save skill** on the file card. Note that
in chat there's no working directory — the target has to be an uploaded and
extracted archive, and git-derived tabs (PRs, commit history) will report as
unavailable rather than guessing.

## Frontmatter notes

- `argument-hint` is deliberately **not** in the frontmatter. Claude Code
  supports it, but the claude.ai/Cowork skill schema rejects unknown keys, so
  including it would break the upload path. If you install CLI-only, add this
  line yourself for nicer autocomplete:
  `argument-hint: "[path] [--skip-interview]"`
  The arguments work either way — they're documented in the skill body.
- `allowed-tools` limits the skill to read, search, write, edit, and shell.
  Shell access is required for `git`, `gh`, `az`, `glab` and the skill's own
  scripts; edit is used only by `fix`, inside a worktree. Audit and watch
  are read-only by instruction, not by tool restriction. What *is* enforced
  mechanically: stored verify commands pass an allowlist before they run
  (`scripts/rcc_verify.py`), and `fix` refuses on a dirty tree and never
  pushes or merges (`scripts/rcc_fix.py`).
- **Python 3** (standard library only) is required for the scripts. Without
  it the skill still writes the record; rendering, checking, watch and fix
  are unavailable.
- The description is 1084 characters, within Claude Code's ~1,536-character
  cap. If you edit it, stay under — a truncated description silently degrades
  autonomous invocation.

## Uninstall

```bash
rm -rf ~/.claude/skills/repo-command-center      # personal
rm -rf .claude/skills/repo-command-center        # project
```
