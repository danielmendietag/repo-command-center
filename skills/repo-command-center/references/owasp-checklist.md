# OWASP Top 10 (2021) — Static Assessment Map

Read when building the OWASP tab. The 2021 list is the current edition; if a
newer edition has been published since, check before using this file and note
the edition in the report.

## The honesty constraint

Static code review can genuinely clear some of these categories and cannot
touch others. A report that marks all ten Pass after reading source files is
lying, and it's the kind of lie that gets believed because it looks thorough.

Use four states:

- **Pass** — checked, and the codebase demonstrates the control.
- **At Risk** — specific weaknesses found, not yet exploitable-confirmed.
- **Fail** — concrete defect present, with file:line.
- **Not Assessable** — requires runtime, infra, or config outside this repo.

`Not Assessable` is a legitimate and common answer. Say what would be needed
to assess it — that turns a gap into an action item.

---

## A01 — Broken Access Control
**Statically visible.** Look for: endpoints without authorization attributes/
middleware (`[Authorize]`, guards, decorators), IDOR patterns (resource fetched
by ID from request without ownership check), client-side-only route guards,
CORS set to `*`, admin routes sharing the public router.
```bash
grep -rn "AllowAnonymous\|@PermitAll\|permitAll()" --include=*.cs --include=*.java
grep -rn "cors(\|Access-Control-Allow-Origin" -r .
```
Compare the count of route handlers against the count of authorization checks —
a large gap is the finding.

## A02 — Cryptographic Failures
**Statically visible.** Weak algorithms (`MD5`, `SHA1`, `DES`, `ECB`),
hardcoded keys/IVs, secrets in source or `appsettings`/`.env` committed to git,
missing TLS enforcement, passwords stored without a modern KDF (bcrypt/argon2/
PBKDF2), `rejectUnauthorized:false`.
```bash
grep -rniE "md5|sha1\(|DES\b|ECB|rejectUnauthorized" --include=*.{cs,ts,js,java,py,go}
git log --all --diff-filter=A --name-only | grep -iE "\.env$|secrets|\.pem$|\.pfx$"
```
Check git history, not just HEAD — a committed-then-deleted secret is still
compromised.

## A03 — Injection
**Statically visible.** String-concatenated SQL, raw query APIs with
interpolation, unparameterized commands, `eval`, shell exec with user input,
template injection, NoSQL query built from request body.
```bash
grep -rn "FromSqlRaw\|ExecuteSqlRaw\|rawQuery\|\.query(\`" --include=*.{cs,ts,js}
grep -rnE "SELECT .*\+|SELECT .*\\\$\{" -r .
```
Also check output encoding for XSS: `innerHTML`, `dangerouslySetInnerHTML`,
`bypassSecurityTrust*`, `v-html`.

## A04 — Insecure Design
**Partially assessable.** Not a grep target — this is architectural. Look for
absent rate limiting, no lockout on auth, missing tenant isolation in a
multi-tenant model, trust boundaries not enforced, no threat model in docs.
Assess honestly and lean toward `At Risk` when the design intent is undocumented.

## A05 — Security Misconfiguration
**Partially assessable.** In-repo: debug flags on, verbose errors returned,
default credentials in compose files, containers running as root, missing
security headers (CSP, HSTS, X-Frame-Options), permissive storage ACLs in IaC.
Runtime/infra config is **Not Assessable** from source alone — say which half
you checked.

## A06 — Vulnerable and Outdated Components
**Statically visible and the most factual item in this tab.** Read lockfiles
for resolved versions; flag EOL runtimes and frameworks more than two majors
behind. Use `gh api .../dependabot/alerts` when available; `npm audit --json`
and `dotnet list package --vulnerable` only if they run offline against an
existing lockfile — don't install to check.

## A07 — Identification and Authentication Failures
**Statically visible.** Session fixation, missing MFA support, weak password
policy in validators, JWTs with `alg:none` accepted or no expiry validation,
long-lived tokens, credentials in query strings, no logout invalidation.
```bash
grep -rn "ValidateLifetime\s*=\s*false\|verify:\s*false\|algorithms.*none" -r .
```

## A08 — Software and Data Integrity Failures
**Statically visible.** Unsigned/unpinned CI actions (`uses: x@main`),
dependencies from unofficial registries, unsafe deserialization
(`BinaryFormatter`, `pickle.loads`, `yaml.load` without SafeLoader),
auto-update without signature verification, missing lockfile.

## A09 — Security Logging and Monitoring Failures
**Usually Not Assessable.** You can see whether a logging framework exists and
whether auth events are logged; you cannot see whether anyone monitors it or
whether alerts fire. Report what's present in code and mark the operational
half unassessed. Also flag the inverse risk: secrets or PII written to logs.

## A10 — Server-Side Request Forgery
**Statically visible.** User-controlled URLs passed to HTTP clients without
allowlisting, webhook/callback URLs accepted from requests, URL fetch in
image/PDF processing, cloud metadata endpoint reachable.
```bash
grep -rn "HttpClient\|fetch(\|axios\.\|requests\.get" --include=*.{cs,ts,js,py} | grep -iE "req\.|request\.|params|body"
```

---

## Presenting the tab

One row per category: ID · name · status pill · finding · evidence (`file:line`
or "requires runtime review") · recommended action.

Lead the tab with a one-line count — e.g. *2 Fail, 3 At Risk, 3 Pass, 2 Not
Assessable* — so the reader gets the shape before the detail. Then order rows
worst-first; a reader who stops after three rows should have seen the three
things that matter most.
