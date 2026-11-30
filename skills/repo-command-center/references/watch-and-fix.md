# Watch and Fix

Read before a watch run or a fix. Both work from an existing
`reports/rcc-state.json`; neither makes sense without one.

## Watch — the cheap run

An audit is expensive because it forms judgments. A watch forms almost none:
it executes what the last audit wrote down and reads only what moved.

```bash
python3 scripts/rcc_watch.py --state reports/rcc-state.json
```

The script, not you:

- runs every stored verify command that passes the allowlist;
- sets each status from the output — `done`, `open`, or `unchecked` when a
  command was rejected or timed out;
- reports `closed`, `regressed`, `stillOpen`, `rejected`;
- lists `changedFiles` since the commit recorded on the previous run;
- increments `runsOpen` on what is still open and lists `escalate` (three
  runs or more);
- appends a run entry with `kind: "watch"`. Readiness, OWASP counts and
  coverage are **carried forward** and listed under `carried`, because they
  are judgments this run did not re-make. (A delta audit uses `--kind audit`
  instead; see SKILL.md Step 1.)

What is left for you:

1. **Read only `changedFiles`.** Look for new findings in them. A new finding
   gets the next unused ID, a verify command, and a prompt. If more than
   about fifty files changed, say so and recommend a full audit instead of
   sampling silently.
2. **Regressions first.** A finding that was done and reproduces again
   matters more than a new one. Name it at the top of the brief.
3. **Rejected commands are findings.** Report the command text and the
   reason. Do not run it by hand, do not "fix" it so it passes the allowlist.
4. **Escalate.** Anything open for three runs: raise the severity, or record
   it as accepted debt (`"accepted": true` with the reason the user gave).
   Restating it a fourth time unchanged means the record is not being read.
5. **Do not re-score.** If what changed plainly moves readiness, say a full
   audit is due. Don't adjust a carried number by feel.

No interview. If the state file's `context` looks stale — a date passed, a
lifecycle stage that no longer fits — say that in the brief.

Without git, `changedFiles` is unknown: the watch still reports verify
results, and you say that new findings were not looked for.

### On a schedule

A watch is safe to run unattended because it is read-only apart from the
state file. To schedule one, the user creates a recurring task in their
harness whose instruction is `/repo-command-center watch <path>`, on whatever
cadence the repo moves at — weekly is usually enough. Setting that up is the
user's decision; mention it once, don't create it.

An unattended watch must never start a fix.

## Fix — the verify command is the acceptance test

A prompt in the record is a draft for a person to choose. `fix` is what
happens after they choose one.

```bash
python3 scripts/rcc_fix.py prepare P-07 --state reports/rcc-state.json
python3 scripts/rcc_fix.py finish  P-07 --state reports/rcc-state.json
python3 scripts/rcc_fix.py abandon P-07        # only when the user says to discard it
```

### prepare

Refuses, with the reason, unless all of these hold:

- the target is a git repository with no uncommitted changes to tracked files;
- the prompt is `open` and everything in its `dependsOn` is `done`;
- its verify command passes the allowlist;
- the finding **currently reproduces** — if it doesn't, the work is already
  done or the finding was wrong, and a watch is the right move.

Then it creates a worktree on a new branch `rcc/P-07-<slug>` beside the repo
(`<repo>.rcc-worktrees/P-07/`) and writes the briefing and prompt to a file
next to it. A refusal is information for the user. Do not work around one —
not by stashing their changes, not by editing the state file, not by running
the steps by hand.

### The work

- Edit **only inside the worktree**. The user's checkout is not touched.
- Do the prompt's "Verify before changing" step first. If the finding turns
  out to be a false positive, stop, say so, and leave the worktree for
  `abandon`.
- Stay inside the prompt's task and constraints. Something adjacent that
  looks wrong is a new finding for the record, not extra scope.
- Use the repo's own build and test commands from the briefing if the prompt
  calls for them. Don't install dependencies or touch CI, Docker, Kubernetes
  or migrations unless the prompt is about exactly that and the user
  confirmed it.

### finish

Runs the same verify command inside the worktree.

- **Passes** → one commit on the branch citing the prompt and finding IDs,
  with the verify output in the message. If the state file is tracked, the
  items whose own verify commands now pass are marked `done` on that branch.
- **Does not pass** → prints expected and actual, and leaves everything in
  place. Keep working, or stop and report.

Never edit a verify command, an `expectResolved` value, or a status to get a
pass. If the command is wrong — it tests the wrong thing, or the fix is
correct and the command can't see it — say so and let the user decide; that
is a correction to the record, made in the open.

A passing verify means the specific signal is gone. It does not mean the
change is good. Say what you changed, what you ran, and what you did not
check.

### After

Report the branch, the commit, the files changed, and the review command
`finish` prints. **Do not push, merge, or open a pull request** unless the
user asks in this session; approval to fix is not approval to publish. One
prompt per invocation — after it lands, the next unblocked prompt is the
user's choice.
