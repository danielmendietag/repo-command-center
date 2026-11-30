# OWASP Top 10:2025 — Static Assessment Map

Read when building the OWASP tab. This file follows the **2025** list as
published at top10.owasp.org (checked 2026-11-29). Record the edition on the
run entry (`"owaspEdition": "2025"`) and name it in the tab title.

## Edition and IDs

Category numbers changed between 2021 and 2025, and finding IDs are
permanent, so the edition is part of the ID:

- New findings under this list are `F-25-A01` … `F-25-A10`.
- Findings issued under the 2021 list keep the IDs they were given
  (`F-A01` … `F-A10`). Never renumber them. On the first run after the
  switch, each open 2021 finding is either still valid — keep it open under
  its old ID and say which 2025 category it now falls in — or closed by its
  own verify command.

| 2025 | Category | From 2021 |
|---|---|---|
| A01 | Broken Access Control | A01; now also includes SSRF (was A10) |
| A02 | Security Misconfiguration | A05 |
| A03 | Software Supply Chain Failures | expands A06 Vulnerable and Outdated Components |
| A04 | Cryptographic Failures | A02 |
| A05 | Injection | A03 |
| A06 | Insecure Design | A04 |
| A07 | Authentication Failures | A07 Identification and Authentication Failures |
| A08 | Software or Data Integrity Failures | A08 |
| A09 | Security Logging and Alerting Failures | A09 Security Logging and Monitoring Failures |
| A10 | Mishandling of Exceptional Conditions | new |

## The honesty constraint

Static review can genuinely clear some categories and cannot touch others. A
report that marks all ten Pass after reading source files is lying, and it is
the kind of lie that gets believed because it looks thorough.

Four states:

- **Pass** — checked, and the codebase demonstrates the control.
- **At Risk** — specific weaknesses found, not yet confirmed exploitable.
- **Fail** — concrete defect present, with file:line.
- **Not Assessable** — needs runtime, infra, or config outside this repo.

`Not Assessable` is a legitimate and common answer. Say what would be needed
to assess it — that turns a gap into a next step. A category that does not
apply to this kind of repo (no server, no auth, no dependencies) is Not
Assessable with that reason, never Pass.

---

## A01 — Broken Access Control (includes SSRF)
**Statically visible.** Endpoints without authorization attributes or
middleware (`[Authorize]`, guards, decorators), IDOR patterns (resource
fetched by ID from the request with no ownership check), client-side-only
route guards, CORS set to `*`, admin routes sharing the public router.
```bash
grep -rn "AllowAnonymous\|@PermitAll\|permitAll()" --include=*.cs --include=*.java
grep -rn "cors(\|Access-Control-Allow-Origin" -r .
```
Compare the count of route handlers against the count of authorization
checks — a large gap is the finding.

SSRF lives here now: user-controlled URLs passed to HTTP clients without
allowlisting, webhook or callback URLs accepted from requests, URL fetch in
image/PDF processing, cloud metadata endpoint reachable.
```bash
grep -rn "HttpClient\|fetch(\|axios\.\|requests\.get" --include=*.{cs,ts,js,py} | grep -iE "req\.|request\.|params|body"
```

## A02 — Security Misconfiguration
**Partially assessable.** In-repo: debug flags on, verbose errors returned,
default credentials in compose files, containers running as root, missing
security headers (CSP, HSTS, X-Frame-Options), permissive storage ACLs in
IaC. Runtime and infra config is **Not Assessable** from source alone — say
which half you checked.

## A03 — Software Supply Chain Failures
**Statically visible, and the most factual item in this tab.** Wider than
outdated packages:

- Resolved versions in lockfiles; EOL runtimes; frameworks more than two
  majors behind. Missing lockfile is itself a finding.
- Dependencies from unofficial registries or git URLs; unpinned ranges on
  anything security-relevant.
- CI actions unpinned or pinned to a branch (`uses: x@main`); build steps
  that pipe a download into a shell.
- No SBOM or provenance where the project publishes artifacts.

Use `gh api .../dependabot/alerts` when available; `npm audit --json` and
`dotnet list package --vulnerable` only if they run offline against an
existing lockfile — don't install to check.

## A04 — Cryptographic Failures
**Statically visible.** Weak algorithms (`MD5`, `SHA1`, `DES`, `ECB`),
hardcoded keys or IVs, secrets in source or committed config, missing TLS
enforcement, passwords stored without a modern KDF (bcrypt, argon2, PBKDF2),
`rejectUnauthorized:false`.
```bash
grep -rniE "md5|sha1\(|DES\b|ECB|rejectUnauthorized" --include=*.{cs,ts,js,java,py,go}
git log --all --diff-filter=A --name-only | grep -iE "\.env$|secrets|\.pem$|\.pfx$"
```
Check git history, not just HEAD — a committed-then-deleted secret is still
compromised. Record that the file exists and where; do not open it.

## A05 — Injection
**Statically visible.** String-concatenated SQL, raw query APIs with
interpolation, unparameterized commands, `eval`, shell exec with user input,
template injection, NoSQL query built from a request body.
```bash
grep -rn "FromSqlRaw\|ExecuteSqlRaw\|rawQuery\|\.query(\`" --include=*.{cs,ts,js}
grep -rnE "SELECT .*\+|SELECT .*\\\$\{" -r .
```
Also output encoding for XSS: `innerHTML`, `dangerouslySetInnerHTML`,
`bypassSecurityTrust*`, `v-html`.

In a repo that drives an LLM or agent, prompt injection belongs here:
untrusted text (web pages, tickets, file contents) concatenated into
instructions, or tool output executed without a check.

## A06 — Insecure Design
**Partially assessable.** Not a grep target — this is architectural. Absent
rate limiting, no lockout on auth, missing tenant isolation in a
multi-tenant model, trust boundaries not enforced, no threat model in docs.
Lean toward `At Risk` when the design intent is undocumented.

## A07 — Authentication Failures
**Statically visible.** Session fixation, no MFA support, weak password
policy in validators, JWTs with `alg:none` accepted or no expiry validation,
long-lived tokens, credentials in query strings, no logout invalidation.
```bash
grep -rn "ValidateLifetime\s*=\s*false\|verify:\s*false\|algorithms.*none" -r .
```
Ask in the interview whether a gateway in front does this work; frequently
it does what the service appears to skip.

## A08 — Software or Data Integrity Failures
**Statically visible.** Unsafe deserialization (`BinaryFormatter`,
`pickle.loads`, `yaml.load` without SafeLoader), auto-update without
signature verification, data or config loaded from a writable location and
trusted, executing commands or code read from a file other people can edit.
(Dependency and CI provenance moved to A03.)

## A09 — Security Logging and Alerting Failures
**Usually Not Assessable.** You can see whether a logging framework exists
and whether auth events are logged; you cannot see whether an alert fires or
anyone receives it. Report what is in code and mark the operational half
unassessed. Also flag the inverse risk: secrets or PII written to logs.

## A10 — Mishandling of Exceptional Conditions
**Statically visible.** New in 2025. What the code does when something goes
wrong:

- Swallowed errors: empty `catch`, `except: pass`, ignored `Result`/`err`.
- **Failing open** — an exception in an auth, validation or payment path
  that falls through to the permissive branch.
- Stack traces or internal detail returned to clients.
- No timeout, retry bound or resource cleanup on external calls;
  unhandled promise rejections; missing global error handler.
- Inputs at the edge of their type never checked: null, empty, overflow.
```bash
grep -rnE "catch\s*(\([^)]*\))?\s*\{\s*\}|except:\s*pass|catch \(_\) \{\}" -r .
grep -rnE "_ = err|\.catch\(\(\) => \{\}\)" -r .
```
Count sites, then open the ones on security-relevant paths: a swallowed
error in a logger is debt, in a permission check it is a Fail.

---

## Presenting the tab

Set the tab's `title` to name the edition. Lead the summary with the count —
*2 Fail, 3 At Risk, 3 Pass, 2 Not Assessable* — then a `strip` figure, then
the findings table worst-first, so a reader who stops after three rows has
seen the three that matter. Every Fail and At Risk gets a snippet or a
command output. Every Not Assessable states what access would settle it.
