# Evidence Map

What to run, what to read, and how to classify what you find. Read this during
Step 1 (evidence sweep).

## Contents
- Platform detection
- Per-stack commands
- Architecture signals
- Violation heuristics
- Live state (PRs, issues)
- Sampling large repos

---

## Platform detection

Classify the repo before deciding which tabs render. Check in this order and
take the first confident match; note ambiguity in the report rather than
forcing a category.

| Type | Markers |
|---|---|
| **Mobile — iOS** | `*.xcodeproj`, `*.xcworkspace`, `Info.plist`, `Podfile`, `*.swift` |
| **Mobile — Android** | `build.gradle` + `AndroidManifest.xml`, `*.kt`/`*.java` under `app/src` |
| **Mobile — cross** | `pubspec.yaml` (Flutter), `app.json` + `react-native` dep, `.csproj` with MAUI |
| **Web frontend** | `index.html` + bundler config, `angular.json`, `next.config.*`, `vite.config.*`, `nuxt.config.*` |
| **API / service** | `Program.cs`/`Startup.cs`, `main.go`, `app.py` + FastAPI/Flask, Express entrypoint, controllers without views |
| **Library / package** | Publishable manifest (`"main"`+`"types"`, `.nuspec`, `setup.py`) and no app entrypoint |
| **Infra** | Predominantly `*.tf`, `*.bicep`, `*.yaml` k8s manifests, Helm charts |
| **Monorepo** | `turbo.json`, `nx.json`, `lerna.json`, `pnpm-workspace.yaml`, `*.sln` with many projects |

A monorepo gets classified per-workspace where feasible; report the mix.
Mobile detection is what gates tab 7 — get it right before generating.

---

## Per-stack commands

Run what applies. Everything here is read-only — never run install, build,
migration, or test commands that mutate state or hit the network without
asking first. An audit that modifies the repo it's auditing is a bug.

**Universal**
```bash
git log -1 --format='%H %cd %an'
git log --oneline -30
git branch -a --sort=-committerdate | head -20
git tag --sort=-creatordate | head -10
git shortlog -sne --all | head -15
find . -path ./node_modules -prune -o -type f -name '*.md' -print | head -40
```

File census without `cloc`:
```bash
git ls-files | sed 's/.*\.//' | sort | uniq -c | sort -rn | head -25
git ls-files | wc -l
```

Without git (an extracted archive, a plain folder) — the same census with `find`:
```bash
find . -type f -not -path '*/node_modules/*' -not -path '*/.git/*' -not -name '.env*' \
  | sed 's/.*\.//' | sort | uniq -c | sort -rn | head -25
find . -type f -not -path '*/node_modules/*' -not -path '*/.git/*' | wc -l
```
A non-git target has no history, branches or PRs: say so in the report and
use file modification dates only as weak evidence.

**Node / TypeScript** — `package.json` (deps, scripts, engines), lockfile for
resolved versions, `tsconfig.json` for `strict`, `.eslintrc*`, `jest.config*`/
`vitest.config*`. Check `npm ls --depth=0` only if `node_modules` already
exists; don't install.

**.NET** — `*.sln`, `*.csproj` (`TargetFramework`, `PackageReference`),
`Directory.Build.props`, `.editorconfig` analyzer rules, `appsettings*.json`
for connection strings and secrets-in-config smells.

**Python** — `pyproject.toml`/`requirements*.txt`/`Pipfile`, `.python-version`,
`ruff`/`flake8`/`mypy` config, `tests/` layout.

**Java / Kotlin** — `pom.xml` or `build.gradle(.kts)`, Spring profiles,
`application*.yml`.

**Go** — `go.mod` (module path, Go version), `internal/` vs `pkg/` split.

**Flutter / Dart** — `pubspec.yaml`, `analysis_options.yaml`, `lib/` structure,
platform folders under `ios/` and `android/`.

**CI/CD** — `.github/workflows/*.yml`, `azure-pipelines.yml`, `.gitlab-ci.yml`,
`Jenkinsfile`, `bitbucket-pipelines.yml`. Extract: triggers, test steps,
security scanning, deploy targets, environment gates.

**Containers / IaC** — `Dockerfile` (base image age, non-root user, multi-stage),
`docker-compose*.yml`, `*.tf`, `*.bicep`, `k8s/` manifests, Helm charts.

---

## Architecture signals

Layer naming is the cheapest signal. Folders like `Domain/`, `Application/`,
`Infrastructure/`, `Api/` suggest Clean/onion; `models/ views/ controllers/`
suggests MVC; `features/` or `modules/` suggests feature-slicing; `bloc/` or
`viewmodels/` suggests BLoC/MVVM.

Then verify the layering actually holds — the naming is the *claim*, and the
imports are the *evidence*. Grep for imports that cross boundaries in the wrong
direction:

```bash
grep -rn "Infrastructure\." --include=*.cs Domain/ 2>/dev/null
grep -rn "from '.*infrastructure" --include=*.ts src/domain 2>/dev/null
grep -rn "import.*repositories" --include=*.dart lib/presentation 2>/dev/null
```

A repo whose folders say Clean Architecture while its domain layer imports EF
Core is exactly the finding this report exists to surface.

---

## Violation heuristics

Each of these is a *lead*, not a verdict — open the file and confirm before
writing it up. False positives in this tab destroy trust in the whole report.

| Signal | Grep | Usually means |
|---|---|---|
| Business logic in controllers | Controllers >200 lines, direct DbContext use | Layering breach |
| Direct DB access outside repos | `DbContext`/`prisma.` outside data layer | Repository pattern bypassed |
| Fat components | Components >400 lines | Missing decomposition |
| God classes | Files >800 lines | SRP violation |
| Secrets in source | `password\s*=`, `api[_-]?key\s*=`, `Bearer [A-Za-z0-9]` | Credential exposure — verify, then treat as critical |
| Swallowed errors | `catch\s*{\s*}`, `except:\s*pass` | Silent failure |
| Sub leaks (Angular/Rx) | `.subscribe(` without `takeUntil`/`async` | Memory leak |
| Circular deps | Mutual imports between modules | Boundary failure |
| TODO density | `TODO\|FIXME\|HACK\|XXX` counts by folder | Debt concentration |
| Dead config | Unused env vars, commented-out blocks | Drift |

Report each as: rule broken · `file:line` · severity · why it matters here.

---

## Live state

```bash
gh pr list --state open --json number,title,author,createdAt,isDraft,reviewDecision,statusCheckRollup
gh issue list --state open --json number,title,labels,assignees,milestone
gh api repos/{owner}/{repo}/dependabot/alerts --jq '.[].security_advisory.severity' 2>/dev/null
```

GitLab: `glab mr list`, `glab issue list`.
Azure DevOps: `az repos pr list --status active`, `az boards query`.

If none are authenticated, don't fake it. Fall back to:
```bash
git for-each-ref --format='%(refname:short) %(committerdate:relative)' refs/remotes | head -20
git log --oneline origin/main..HEAD 2>/dev/null | wc -l
```
and label the tab as derived from local git state only.

---

## Sampling large repos

Above roughly 2,000 source files, read representatively rather than
exhaustively:

1. All manifests, configs, CI files, and root docs — always, in full.
2. Entry points and the largest 20 files by line count.
3. One representative file per detected layer or module.
4. Full-text grep for violation heuristics (cheap at any scale).

Then state the approach in the Architecture tab: how many files exist, how many
you read, and how you chose. A reader who knows the sampling can calibrate the
confidence; a reader who doesn't will over-trust the result.
