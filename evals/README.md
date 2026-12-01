# Evals

Two layers.

**Script tests** — no model involved, run on every change:

```bash
python3 evals/test_scripts.py
```

They cover the verify allowlist (stored commands pass, hostile ones are rejected and not
executed), escaping of untrusted repo text, snippet refusal for secret-shaped paths, rendering
and checking the self-audit fixture in each language, and `rcc_check.py` catching a broken
state file.

**Fixtures** — `evals.json` lists repos by local path, or by a git tag of this repository
(`git:v1.0.0`, materialised at test time), with mechanical expectations for a real
run of the skill. Three fixtures: this skill's own v1 package, a Flutter monorepo with a
long-lived schema-1 record, and a Dart CLI with prior HTML reports and no state file. The last
two live on the owner's machine and are never written to by a test. Record each full run
under `runs` with its date, skill version, commit and each expectation's result; a failure is
recorded, and the expectation is not edited in the same change.

Nothing here is installed with a personal copy of the skill; `evals/` sits outside `skills/`.
