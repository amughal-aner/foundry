# Framework layer map (S5T1)

> **Status:** ready for tech-lead review · **Date:** 2026-11-30
> **Evidence:** read-only discovery of three repos on different stacks, plus foundry's own existing rules.

| Key | Repo | Stack | Record |
|---|---|---|---|
| **F** | fastapi/full-stack-fastapi-template @ `f8c6c14` | Python + TypeScript, Postgres, Docker | [discovery/full-stack-fastapi-template.md](discovery/full-stack-fastapi-template.md) |
| **P** | pocketbase/pocketbase @ `7f2773e` | Go + Svelte, embedded SQLite | [discovery/pocketbase.md](discovery/pocketbase.md) |
| **M** | maybe-finance/maybe @ `77b5469` | Ruby on Rails, Postgres, Redis | [discovery/maybe.md](discovery/maybe.md) |
| **X** | foundry (this repo) | existing hooks, template, packs, skills | `plugins/foundry/` |

Discovery was read-only: no installs, builds, tests, DB access or network calls beyond the clone.
`git status` was clean in all three clones afterwards.

## How rules were classified

| Layer | Where it lives | Test a rule must pass |
|---|---|---|
| **Global** | `~/.claude/CLAUDE.md` (< 60 lines), or a hook / deny rule | Applies to **every** task in **every** repo, **and** getting it wrong can do damage that's hard to undo. Hook- or deny-enforced rules cost no prompt lines. |
| **Skill** | `SKILL.md` loaded on demand; stack packs as path-scoped rules | Needed only for **some tasks** (review, planning, migrations, writing tests) or some file types. |
| **Project** | repo `CLAUDE.md` (< 150 lines), written by discovery | A **fact about one repo**: a command, path, trigger, convention or exception. |

**The split rule:** the framework holds the *process* ("find what triggers a deploy"); the project file
holds the *fact* ("push to `master` deploys"). A project fact that only restates a global rule is dropped
from the project file.

## Global layer

Prose rules (these go in `~/.claude/CLAUDE.md`):

| ID | Rule | Evidence |
|---|---|---|
| G1 | **Explore first.** Read the README, CONTRIBUTING, any existing AI instructions and the code you'll touch before changing anything. | M (general-rules), F, P, X |
| G2 | **Plan and wait.** For anything beyond a trivial fix, propose a plan and wait for approval before implementing. | F (Discussion first), P (issue first), X (plan-feature) |
| G3 | **Ask before dangerous actions:** deleting files; adding, upgrading or removing dependencies; changing CI, workflow, build or config files; running migrations; touching credentials. | F (dependency guard, zizmor), M (no auto-migrations, `rails credentials`, minimize deps), P (`go mod tidy` in release), X (python.md) |
| G4 | **Minimal, scoped edits.** Change only what the task needs; no drive-by refactors or reformatting. | F (focused PRs), P (branch per fix), M (simplicity) |
| G5 | **Verify before finishing.** Run the project's tests, lint and type-check in check-only form. Report failures as failures. | F, P, M (all gate PRs on these), X (`/verify`) |
| G6 | **Know what a command writes before running it.** Scripts named lint, build, setup or test may rewrite files, reset databases, delete volumes or start servers. Prefer check-only variants; ask otherwise. | F (`lint` = `--write --unsafe`; `test.sh` runs `down -v`), P (`build` runs `dprint fmt`), M (`bin/setup` restarts the app and prepares the DB; `-a` autocorrect; "don't run rails server") |
| G7 | **Check which database tests write to** before running them. If it's not an isolated test DB, stop and ask. | F (tests share the dev DB and delete all users and items), M (`POSTGRES_DB` overrides the test DB name), P (isolated temp copy, the positive case) |
| G8 | **Never hand-edit generated files.** Find the generator and run it (with approval if it mutates). | F (`*.gen.ts`, email templates), P (`ui/dist`, `types.d.ts`), M (`schema.rb`, vendored JS) |
| G9 | **Find what triggers a deploy or release** before pushing, merging or tagging. Never push, tag or publish without approval. | F (push to `master` deploys and migrates prod), P (`v*` tag releases), M (`main` or tag publishes an image) |
| G10 | **Outward-facing actions need approval:** PRs, issues, comments, publishing. Respect a repo's AI-contribution policy. | F, P (both reject low-effort AI PRs) |
| G11 | **Never read, print or commit secrets.** A tracked `.env` is not proof that it's safe or current. | F (tracked `.env`), M (VCR secret filters), X |
| G12 | **Add or update tests with every behavior change.** A change that alters behavior isn't finished until a test covers it. | F (CONTRIBUTING: "update tests if you're changing functionality"), P (CONTRIBUTING: "add unit/integration tests for your changes"), M (testing.mdc: "write tests as you go") |

Enforced rules (hooks or deny rules, so no prompt lines; already shipped by foundry):

| ID | Rule | Mechanism |
|---|---|---|
| H1 | Block `rm -rf` / `Remove-Item -Recurse -Force` on root, home or the project dir | `guard_bash.py` + deny rules |
| H2 | Block `git push --force` | `guard_bash.py` + deny rules |
| H3 | Block piping downloads into a shell (`curl … \| sh`) | `guard_bash.py` |
| H4 | Block reading `.env` / `.env.*` (except `.example` / `.sample`) | `guard_bash.py` + `Read` deny rules |
| H5 | Block edits to `*.pem`, `*.key`, `id_rsa*`, `secrets/`, `.git/` | `protect_paths.py` |

## Skill layer

| ID | Rule | Skill | Evidence |
|---|---|---|---|
| K1 | Discovery procedure: read-only inventory, approval checkpoints, write or merge a project `CLAUDE.md` (< 150 lines) | `project-discovery` (S5T3; `bootstrap` today) | F, P, M, X |
| K2 | Keeping AI instructions healthy: one source of truth (no CLAUDE.md / `.cursor` duplication), stay under budget, no facts copied from other projects | `project-discovery` (update mode) | M (272-line CLAUDE.md; rules duplicated; a Prisma example in a Rails repo) |
| K3 | Plan a feature: interview, read code, ordered steps with a verify step each | `plan-feature` | X |
| K4 | Code review checklist: correctness, error handling, tests, readability, scope | `review-diff` | X, F (PR checklist), M |
| K5 | Security review: OWASP, authn/authz, injection, secrets, dependencies; STRIDE | `threat-model` | X, M (brakeman), F (zizmor) |
| K6 | Architecture decisions recorded as ADRs with 2+ options | `system-design` | X, F (architecture changes need a Discussion) |
| K7 | Product/UX brief: flows, edge and error states, acceptance criteria | `product-brief` | X |
| K8 | Commit: verify, then write the message in the **repo's** convention (Conventional Commits only if none) | `commit` | X (none of F/P/M mandate Conventional Commits) |
| K9 | Bug fix: write a failing test, see it fail, then fix | testing skill or pack | X |
| K10 | Test quality: one behavior per test; test command boundaries, not internals; mock only what's needed; no real network or secrets (record external HTTP) | testing skill or pack | M (testing.mdc, VCR), X (testing.md) |
| K11 | Schema change: edit the model → generate the migration with the project's tool → review → commit the generated file. Apply only to a local DB. | new `db-migration` workflow skill (S6T3) | F (Alembic), M (Rails), P (Go migrations) |
| K12 | Before finishing, check whether changed sources feed a generated artifact (API client, embedded UI, type stubs) and regenerate it | `commit` / verify step | F (pre-commit regenerates the client), P (CI rebuilds `ui/dist`) |
| K13 | Python: run through the project runner (never bare `pip install`); type hints on public functions; no bare `except`; `pathlib`; `logging` in library code; validate input at the boundary | Python pack rules (`**/*.py`) | X |
| K14 | pytest style: plain `assert`, `parametrize`, shared fixtures, `tmp_path` / `monkeypatch` | Python pack rules (`tests/**`) | X |

K11 appears in all three repos but only matters for schema work, so it's a Skill (see decision 1).

## Project layer

Each repo's facts. Discovery generates these locally; they are never bundled in the plugin.

**F: full-stack-fastapi-template**
- F1 Commands: `uv sync`; tests `uv run bash scripts/tests-start.sh` (in `backend/`); lint `backend/scripts/lint.sh`; frontend `bun run lint` (writes); `uv run prek run --all-files`.
- F2 Backend tests use the **dev** `DATABASE_URL` and delete all `User` / `Item` rows at the end. Run them only against a throwaway DB.
- F3 `scripts/test.sh` runs `docker compose down -v` (drops `app-db-data`). Needs approval.
- F4 Check-only frontend lint: `biome check` without `--write`.
- F5 Generated: `frontend/src/client/**` (`scripts/generate-client.sh`), `routeTree.gen.ts`, `backend/app/email-templates/*.html` (from `packages/react-email`).
- F6 Push to `master` → `deploy.yml` runs migrations against the production DB, then `fastapi deploy`.
- F7 Only org members may change `pyproject.toml` / `uv.lock`.
- F8 mypy strict; no `print` (ruff T201); coverage ≥ 90 %.
- F9 `.claude/skills/{fastapi,sqlmodel}` are symlinks into `.venv`; they work only after `uv sync`.
- F10 Tracked `.env` holds dev defaults only; deploy secrets are in CI.
- F11 Big changes need a GitHub Discussion first.

**P: pocketbase**
- P1 Commands: `make test`, `make lint`; run with `cd examples/base && go run main.go serve` (writes `pb_data/`).
- P2 After UI changes, run `cd ui && npm run build` (formats source, rebuilds `ui/dist`) and commit `ui/dist`.
- P3 `types.d.ts` is generated by `make jstypes`.
- P4 `tests/data/*.db` is the shared test fixture; tests copy it to a temp dir. Don't modify it casually.
- P5 Pushing a `v*` tag publishes a release.
- P6 PRs are limited to collaborators; LLM contributions aren't accepted.
- P7 Format with `gofmt` + `goimports`; the linter set is fixed in `golangci.yml`.
- P8 Tests use Go's standard `testing` package (no third-party test framework).

**M: maybe**
- M1 Commands: `bin/rails test` (`path:line` for one test); `bin/rubocop`; `bundle exec erb_lint`; `bin/brakeman --no-pager`; `npm run lint`.
- M2 Use `Current.user` / `Current.family`, never `current_user` / `current_family`.
- M3 Minitest + fixtures (2–3 per model), mocha, VCR. Never RSpec or factories.
- M4 Business logic in `app/models` (no `app/services`); concerns and POROs.
- M5 Hotwire first: native `<dialog>` / `<details>`, Turbo frames, declarative Stimulus, ViewComponent vs partial rules.
- M6 Tailwind functional tokens; `icon` helper, never `lucide_icon`; no new design-system styles without permission.
- M7 Hardcode English strings (ignore i18n).
- M8 Don't run `rails server`, `touch tmp/restart.txt` or `rails credentials`.
- M9 `POSTGRES_DB` overrides the test DB name; make sure it's unset before running tests.
- M10 Push to `main` or a `v*` tag publishes the Docker image to ghcr.io.
- M11 `db/schema.rb` is generated by migrations.

Dropped as restatements of global rules: M "do not automatically run migrations" (G3), M "minimize
dependencies" (G3), F "keep PRs focused" (G4), "run all checks before a PR" in all three (G5), and
"add or update tests with changes" in all three (G12).

## Universal safety rules found in discovery

These go beyond foundry's current hooks: G6, G7, G8, G9, G10 and G11. Before discovery, foundry enforced
only H1–H5 and covered none of the database, generated-file or deploy-trigger risks.

| Risk | F | P | M |
|---|---|---|---|
| Tests write to a non-isolated DB | **Yes** (dev DB, deletes rows) | No (temp copy) | **Conditional** (`POSTGRES_DB`) |
| A "lint", "build" or "setup" command rewrites files or state | **Yes** | **Yes** | **Yes** |
| Committed generated files | **Yes** | **Yes** | **Yes** |
| Push or tag deploys or publishes | **Yes** (prod migrations) | **Yes** | **Yes** |
| Repo restricts AI contributions | **Yes** | **Yes** | No |

## What this changes in foundry today

| Current location | Rule | New layer | Follow-up |
|---|---|---|---|
| `templates/CLAUDE.md.tmpl` § Workflow: "plan first > 2 files" | G2 | Global | Remove from the template (S5T2) |
| same: "run `/verify` before committing" | G5 | Global | Remove from the template (S5T2) |
| same: "failing test first" | K9 | Skill | Move to the testing skill or pack |
| same: "Conventional Commits" | K8 | Skill | Project file only if the repo mandates it |
| `packs/python/rules/python.md`: "don't add a dependency without saying so" | G3 | Global | Remove from the pack |
| no `~/.claude/CLAUDE.md` exists | G1–G12 | Global | Write it in S5T2 (est. 30–40 lines) |
| bootstrap: no DB, generated-file or deploy-trigger checks | G6–G9 facts | Project | Discovery must record F2/F5/F6-style facts (S5T3) |

## Classification decisions
The tech lead can overrule any of these in review.

1. **Migrations (K11) are a Skill, not Global.** The workflow appears in all three repos, but it only
   matters for schema work. The dangerous part, running migrations without approval, is already
   Global (G3). Keeping the rest out of the global file saves lines in every session.
2. **Stack packs (K13, K14) are part of the Skill layer.** They are path-scoped and load on demand, which is
   how skills behave. That keeps the model at three layers, as S5 defines.
3. **Delivering the global layer.** A plugin can't load instructions by itself. The plugins/components docs say:
   "Claude Code doesn't load a `CLAUDE.md` at the plugin root". Plugins also have no install or update
   hook, and their `settings.json` keeps only `agent` and `subagentStatusLine`. So, as S5T4 already
   anticipates, the global file needs a small setup command that installs it at user level. The
   alternatives were rejected:
   - A SessionStart hook would apply the rules only where the plugin is enabled.
   - A forced output style overrides the user's own style and drops the built-in coding instructions.

   The exact command is S5T2/S5T4 scope.
4. **Project file length:** S5's 150 lines is the hard cap, and bootstrap's 80 lines stays the target.
   Shorter is cheaper on every turn. Applied in S5T3.
5. **Enforcing G8 with a hook** that blocks edits to files marked "generated / do not edit" is a good idea, but it
   isn't needed to define the layers. Left as a follow-up; G8 stays a written rule for now.
