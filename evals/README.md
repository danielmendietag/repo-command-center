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
run of the skill. One fixture exists (this skill's own v1 package). The other two are
placeholders: they need repos the owner names, one mobile and one service. Record each full
pass under `runs` with its date and skill version.

Nothing here is installed with a personal copy of the skill; `evals/` sits outside `skills/`.
