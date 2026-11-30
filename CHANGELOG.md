# Changelog

IDs in parentheses in entries up to 2.0.0 belong to an earlier self-audit record that was
removed; they do not match the current record, which was started as a new baseline on
2026-11-29 and is located by `.rcc-record`.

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
