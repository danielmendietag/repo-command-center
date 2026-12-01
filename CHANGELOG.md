# Changelog

IDs in parentheses in entries up to 2.0.0 belong to an earlier self-audit record that was
removed; they do not match the current record, which was started as a new baseline on
2026-11-29 and is located by `.rcc-record`.

## Unreleased

IDs here refer to the current record (baseline 2026-11-29).

**Added**
- `.rcc-record`: a one-line pointer file at the target root holding the record directory when
  it is not `reports/`. `SKILL.md` Step 0 states the lookup order once; Render and Watch say
  what to do when no record is found (V-05, P-03).
- `rcc_verify.py --root` (alias of `--cwd`). `rcc_verify.py`, `rcc_watch.py` and `rcc_fix.py`
  use the git top level of the current directory when its record is the `--state` file (P-03).
- `stale` status set by the scripts: a verify command whose exit status says it could not run
  (path gone, tool missing) no longer closes its item. Reason in `verify.lastError`, listed
  under `stale` in the summary and counted in the brief (V-02, P-02).
- `.github/workflows/tests.yml`: the script tests run on every push and pull request, with
  both actions pinned by commit SHA and read-only permissions (G-02, P-05).
- `evals/evals.json`: the two placeholder fixtures are named (a Flutter monorepo with a
  schema-1 record, a Dart CLI with prior HTML reports) and the first three runs are recorded,
  with each expectation marked and what failed outside them (G-01, P-06).
- `rcc_watch.py --kind audit`: the run entry a delta audit fills in, with scores left null;
  `rcc_check.py` fails until they are filled (V-06, P-08).

**Changed**
- Verify allowlist tightened: no file writes through `uniq`, `sort -o`, `git --output=` or
  `git tag`; no reads outside the repo or of secret-shaped files through `grep -e`, later
  pipeline stages, `--files0-from`, `git show REV:path` or whole-repo recursive grep.
  `state-schema.md` now matches the code (F-25-A08, F-25-A01, V-01, P-01).
- Verify allowlist, second pass: `-o` inside a `sort` flag cluster, abbreviated long options
  (`--outp=`, `--recurs`, `--regex=`), whole-repo grep spelled `./.` or with `--include=*`,
  globs that can expand to a secret-shaped file in a command that prints contents, and
  secret names in another letter case are all rejected. A verify command that globs
  `*.json` or a bare `*` under `cat`/`grep`/`wc` must now name its files (V-07, V-08, P-09).
- `rcc_fix.py`: refuses when the verify command cannot run, and a timeout is reported instead
  of raising (P-02).
- Reference files: v1 markup instructions and the "How this is applied in v2" banners removed
  from `diagrams.md`, `prompt-library.md`, `baseline-diff.md`, `tab-depth.md` and
  `design-system.md` — 980 to 865 lines (V-04, P-07).
- The fixture render test builds the v1 tree from the `v1.0.0` tag instead of reading a
  sibling folder, so the suite passes on a clean clone; without the tag it is skipped
  (V-03, P-04).

**Known, not fixed**
- The allowlist is a filter, not a sandbox: a recursive grep over a named directory reads
  whatever is in it, and `git show`/`git log -p` print whatever was committed.
- A second run on a schema-1 record rewrites statuses it does not understand: expected values
  such as `non-zero` or `<=2` read as regressions, commands that predate the allowlist become
  `unchecked`, and status words such as `open-partial` are overwritten. Found by the first
  eval pass (see `evals/evals.json`, `runs`); not yet in the record.

## 2.0.0 — 2026-11-29

The record is the product; the report is a rendering of it.

**Added**
- `scripts/` (Python 3, standard library): `rcc_render.py`, `rcc_check.py`, `rcc_verify.py`,
  `rcc_brief.py`, `rcc_watch.py`, `rcc_fix.py` (G-01).
- Four modes in `SKILL.md`: audit, render, watch, fix. Default audit output is the record plus a
  one-screen brief; HTML, Spanish, the Markdown mirror and prompt files are on request (G-04).
- `references/content-schema.md`, `references/watch-and-fix.md`.
- State schema 2: prompt bodies and the briefing live in the record; `skillVersion`,
  `owaspEdition`, `outputBytes` per run. Schema 1 files are read unchanged.
- Verify allowlist, enforced in code; escaping of all repo-derived text (F-A03, F-A08).
- `evals/`: script tests and one fixture (G-02, partly — two fixtures still to be named).
- README, CHANGELOG, complete plugin manifest, git history (G-03, V-07).

**Changed**
- OWASP checklist moved to the 2025 list; new findings are `F-25-Ann`, 2021 IDs stay as issued (V-05).
- Shell: default palette clears 4.5:1 in both themes, chrome fully translated, placeholder check
  ignores quoted code, inline bilingual spans (V-03, V-04, V-09).
- One interview budget, owned by `interview.md`; real placeholder names; non-git census and a
  rule for where `reports/` goes (V-01, V-02, V-08).
- Neutral examples in reference files (V-06).
- `allowed-tools`: WebFetch removed, Edit added for `fix` (F-A01).

**Not verified in this release**
- No full model-driven audit has been run with v2; the scripts are tested against a fixture.
- Behaviour on surfaces without a shell, and as an installed plugin.

## 1.0.0 — 2026-08-31

The skill as installed and used through 2026-11-29. Tagged `v1.0.0`.
