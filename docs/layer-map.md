# Framework layer map (S5T1)

> **Status:** reviewed and signed off by the tech lead (2026-12-07). Decisions D-027 to D-034 are
> accepted; see the [sign-off](#tech-lead-sign-off) at the end.
> **Evidence:** read-only discovery of three repos on different stacks, plus foundry's own existing rules.
> **Date:** first draft 2026-11-30; evidence re-verified 2026-12-04; review fixes 2026-12-07.

| Key | Repo | Stack | Record |
|---|---|---|---|
| **F** | fastapi/full-stack-fastapi-template @ `f8c6c14` | Python + TypeScript, Postgres, Docker | [discovery/full-stack-fastapi-template.md](discovery/full-stack-fastapi-template.md) |
| **P** | pocketbase/pocketbase @ `7f2773e` | Go + Svelte, embedded SQLite | [discovery/pocketbase.md](discovery/pocketbase.md) |
| **M** | maybe-finance/maybe @ `77b5469` | Ruby on Rails, Postgres, Redis | [discovery/maybe.md](discovery/maybe.md) |
| **X** | foundry (this repo) | existing hooks, template, packs, skills | `plugins/foundry/`, listed in [Appendix A](#appendix-a-inventory) |

Discovery was read-only: no installs, builds, tests, DB access or network calls beyond the clone.
`git status` was clean in all three clones afterwards.

**How to read citations:** `F.21` is fact 21 in the fastapi discovery record. Each record gives every fact's
upstream `file:line` (or the command used, for absences and git metadata) and marks inferences *derived*.
`X.nn` is a foundry rule from Appendix A. Every discovery fact appears exactly once in
[Appendix A](#appendix-a-inventory), with **one layer** and one home, plus the rules it is evidence for.
Rule IDs without a dot (`G6`, `K11`, `F2`, `M16`) are entries in this map; IDs with a dot (`F.21`, `M.16`)
are discovery facts.

## How rules were classified

| Layer | Where it lives | Test a rule must pass |
|---|---|---|
| **Global** | `~/.claude/rules/foundry.md` (see decision 3), or a hook / deny rule (see decision 7) | Stack-independent, **and either** (a) it appears in **every** repository examined (F, P and M), which is the ticket's test, **or** (b) it can come up in any kind of task and breaking it can do damage that's hard to undo, so it can't wait for a repo to state it. The **Test** column shows which one each rule meets. |
| **Skill** | `SKILL.md` loaded on demand; stack packs as path-scoped rules | Needed only for **some tasks** (review, planning, migrations, writing tests) or some file types. |
| **Project** | repo `CLAUDE.md` (< 150 lines), written by discovery | A **fact about one repo**: a command, path, trigger, convention or exception. |

**The split rule:** the framework holds the *process* ("find what triggers a deploy"); the project file
holds the *fact* ("push to `master` deploys"). A project fact that only restates a global rule is dropped
from the project file.

## Global layer

Prose rules (draft text in [Appendix B](#appendix-b-draft-global-file-and-token-cost)):

| ID | Rule | Test | Evidence |
|---|---|---|---|
| G1 | **Explore first.** Read the README, CONTRIBUTING, any existing AI instructions and the code you'll touch before changing anything. | **neither** (judgment call, see decision 6) | Only M states it (M.21: "Prior to generating any code, carefully read the project conventions"). For F and P it's inferred: they keep rules an agent can only learn by reading (F.19, F.22 in the backend README; P.13 in CONTRIBUTING) |
| G2 | **Plan and wait.** For anything beyond a small fix, propose a plan and wait for approval before implementing. | **neither** (but named by the ticket, see decision 6) | Ticket S5T1 names "planning before implementing" as a Global example; F.16 (Discussion first for big changes), X.14 (template) |
| G3 | **Ask before dangerous actions:** deleting files; adding, upgrading or removing dependencies; changing CI, workflow, build or config files; running migrations; touching credentials. | b | F.17 (dependency guard), F.20 (workflows are security-audited), M.24 (no auto-migrations), M.08 (migrate / rollback / seed commands), M.31 (`rails credentials`), M.19 (minimize deps), X.20 |
| G4 | **Minimal, scoped edits.** Change only what the task needs; no drive-by refactors or reformatting. | a | F.15 ("Keep PRs focused on a single change"), P.12 (branch per fix "to keep the changes separate for review"), M.22 ("stays within the scope of work") |
| G5 | **Verify before finishing.** Run the project's tests, lint and type-check in check-only form. Report failures as failures. | a | F.15, P.10 (a "good idea to"), M.20 ("Only proceed … if ALL checks pass"); X.17, X.26 |
| G6 | **Know what a command writes before running it.** Scripts named lint, build, setup, test or generate may rewrite files, reset databases, delete volumes or start servers. Prefer check-only variants; ask otherwise. | a, b | F.03, F.05, F.08, F.11, F.12; P.01, P.03, P.06; M.01, M.04, M.05 |
| G7 | **Check which database tests write to** before running them. If it's not an isolated test DB, stop and ask. | a, b | F.21 (dev DB, deletes rows), M.23 (`POSTGRES_DB`), P.14 (isolated temp copy, the positive case) |
| G8 | **Never hand-edit generated files.** Find the generator and run it (with approval if it writes anything else). | a | F.12, F.22; P.15, P.16; M.25, M.26 |
| G9 | **Find what triggers a deploy or release** before pushing, merging or tagging. Never push, tag or publish without approval. | a, b | F.23, F.24; P.17; M.27, M.28 |
| G10 | **Outward-facing actions need approval:** PRs, issues, comments, publishing. Respect a repo's AI-contribution policy. | b | F.29, P.19; M.37 has no policy. Meets (b), not (a): a PR, issue or comment notifies people and gets indexed, and can't be fully withdrawn. X: D-022 already keeps pushing with the user |
| G11 | **Never read, print or commit secrets.** A tracked `.env` is not proof that it's safe or current. | b | F.25 (tracked `.env`), M.29 (VCR secret filters); X.07–X.11, X.19 |
| G12 | **Test behavior changes.** When you change behavior, add or update tests that cover it, to the extent the repo's testing policy asks. | a | F.15 ("Update tests if you're changing functionality"), P.09 ("it is a good idea to … add unit/integration tests", a suggestion), M.12 ("Only write tests for critical and important code paths"; "Write tests as you go, when required"). The wording defers to the repo because P only suggests it and M limits it; M16 records M's limit |

Enforced rules (hooks or deny rules, so no prompt lines; already shipped by foundry). **They are
Global-layer rules** (decision 7, D-034): they are stack-independent and pass test (b). What isn't global
yet is their *delivery*: today they reach only the sessions below, and S5T4 widens that. Their current
scope is:

- **Plugin scope** (hooks): `guard_bash.py` and `protect_paths.py` run in every session where the
  foundry plugin is enabled. If it's installed at user scope, that's every project on the machine (the
  discover-plugins docs: the plugin "is enabled for you in every project on this machine"). If it's
  enabled only by a project's `.claude/settings.json` (which bootstrap writes), it's that repo only. On
  Windows the hooks need Git Bash (D-001).
- **Project scope** (deny rules): they come from `templates/settings.base.json` (and the same list in
  `packs/python/settings.json`), which bootstrap merges into each project's `.claude/settings.json`. Only
  repos that ran bootstrap have them.

| ID | Rule | Mechanism | Scope |
|---|---|---|---|
| H1 | Block recursive force-delete of root, home or the project dir | `guard_bash.py` (`rm`); deny `Bash(rm -rf *)`, `PowerShell(Remove-Item -Recurse -Force *)` (the deny rules block **any** target) | plugin + project |
| H2 | Block `git push --force` (and `-f`, `+refspec`) | `guard_bash.py` (`force_push`); deny `git push --force *` | plugin + project |
| H3 | Block a direct push to `main` / `master` | `guard_bash.py` (`push_main`) | plugin |
| H4 | Block `git reset --hard origin/*` | `guard_bash.py` (`reset_origin`) | plugin |
| H5 | Block `git clean -fdx` | `guard_bash.py` (`clean_fdx`) | plugin |
| H6 | Block piping downloads into a shell (`curl … \| sh`) | `guard_bash.py` (`pipe_shell`) | plugin |
| H7 | Block reading `.env` / `.env.*` (except `.example` / `.sample`) | `guard_bash.py` (`read_env`, shell readers); deny `Read(./.env)`, `Read(./.env.*)` | plugin + project |
| H8 | Block edits to `.env` / `.env.*` (except `.example` / `.sample`) | `protect_paths.py` | plugin |
| H9 | Block edits to `*.pem`, `*.key`, `id_rsa*`, `secrets/`, `.git/` | `protect_paths.py` | plugin |
| H10 | Block reading `secrets/**` | deny `Read(./secrets/**)` | project |

Making H1–H10 apply everywhere (user-scope install, or a setup command that also writes the deny rules
to `~/.claude/settings.json`) is a follow-up for S5T4, listed under [What this changes](#what-this-changes-in-foundry-today).

### Intended overlaps (defense in depth)
- **G11 and H7–H10.** Intended. The hooks are best effort: `guard_bash.py` says plain text matching
  "can't see through `sh -c "$VAR"`, aliases, scripts or encoded commands". They only catch named readers
  and paths, and only where they're enabled. Nothing enforces "don't print or commit a secret". The
  prose rule covers what the hooks can't see, and the hooks catch what the prose can't guarantee.
- **G8 and K12.** Intended, and they cover different mistakes. G8 forbids editing a generated
  *output* and is always on, because a hand edit can happen during any task. K12 catches a stale output
  after you edit its *input*, and runs once, at commit.

## Skill layer

Each rule has one destination.

| ID | Rule | Skill | Evidence |
|---|---|---|---|
| K1 | Discovery procedure: read-only inventory, approval checkpoints, write or merge a project `CLAUDE.md` (< 150 lines) | `project-discovery` (S5T3, D-038) | F, P, M (this exercise), X.25, X.30 |
| K2 | Keeping AI instructions healthy: one source of truth (no CLAUDE.md / `.cursor` duplication), stay under budget, no facts copied from other projects | `project-discovery` (merge into an existing file, S5T3, D-038) | M.32 (272 lines), M.33, M.34 (duplicated rules), M.35 (a Prisma example in a Rails repo) |
| K3 | Plan a feature: interview, read code, ordered steps with a verify step each | `plan-feature` | X.24 |
| K4 | Code review checklist: correctness, error handling, tests, readability, scope | `review-diff` | X.24; F.15 (PR requirements: tests pass, one change, tests updated); M.22 (scope) |
| K5 | Security review: OWASP, authn/authz, injection, secrets, dependencies; STRIDE | `threat-model` | X.24; M.07 (brakeman, `importmap audit`); F.20 (zizmor for workflows) |
| K6 | Architecture decisions recorded as ADRs with 2+ options | `system-design` | X.24; F.16 (architecture changes need a Discussion) |
| K7 | Product/UX brief: flows, edge and error states, acceptance criteria | `product-brief` | X.24 |
| K8 | Commit: verify, then write the message in the **repo's** convention (Conventional Commits only if none) | `commit` | X.16, X.18. None of F, P or M mandates Conventional Commits |
| K9 | Bug fix: write a failing test, see it fail, then fix | new `testing` skill (to be ticketed) | X.15, X.23 |
| K10 | Test quality: one behavior per test; test command boundaries, not internals; mock only what's needed; no real network or secrets (record external HTTP) | new `testing` skill (to be ticketed) | M.11, M.13, M.29, M.30; X.22 |
| K11 | Schema change: edit the model → generate the migration with the project's tool → review → commit the generated file. Apply only to a local DB | new `db-migration` workflow skill (S6T3) | F.13, F.19; M.08, M.24; P.20 |
| K12 | Before committing, check whether changed sources feed a generated artifact (API client, embedded UI, type stubs) and regenerate it | `commit`, step 2 (Verify) | F.11, F.12; P.13, P.15 |
| K13 | Python: run through the project runner (never bare `pip install`); type hints on public functions; no bare `except`; `pathlib`; `logging` in library code; validate input at the boundary | Python pack rules (`**/*.py`) | X.21 |
| K14 | pytest style: plain `assert`, `parametrize`, shared fixtures, `tmp_path` / `monkeypatch` | Python pack rules (`tests/**`, `**/test_*.py`) | X.22 |
| K15 | Whole-repo audit: warn about cost and ask first, then run the specialist subagents in parallel and merge into `docs/audit/` | `audit` | X.28 |
| K16 | Python: after each edit to a `.py` file, run `ruff check --fix` and `ruff format` on that file | Python pack hook (`ruff_on_edit.py`, PostToolUse) | X.27 |

K11 appears in all three repos but only matters for schema work, so it's a Skill (see decision 1).
Stack-specific test rules (K14, M3) stay in packs and project files. The `testing` skill holds only the
stack-independent K9 and K10.

K16 rewrites the whole edited file, so in a repo that doesn't format with ruff it produces exactly the
drive-by reformatting G4 forbids, and it is a command whose writes G6 asks you to know about. It stays
a Skill-layer (pack) rule, but S5T2 should make it run only when the project configures ruff (see
[What this changes](#what-this-changes-in-foundry-today)).

## Project layer

Each repo's facts. Discovery generates these locally; they are never bundled in the plugin.
Source facts are in parentheses.

**F: full-stack-fastapi-template**
- F1 Commands: `uv sync`; tests `uv run bash scripts/tests-start.sh` (in `backend/`); lint `backend/scripts/lint.sh` (check-only); frontend `bun run lint` (writes); format `backend/scripts/format.sh` (writes); `uv run prek run --all-files` (writes); dev `docker compose up -d db mailpit`. (F.01, F.02, F.04, F.07, F.08, F.10, F.11)
- F2 Backend tests use the **dev** `DATABASE_URL` and delete all `User` / `Item` rows at the end. Run them only against a throwaway DB. (F.21)
- F3 `scripts/test.sh` and `scripts/test-local.sh` run `docker compose down -v` (drops `app-db-data`). Needs approval. (F.05)
- F4 Check-only frontend lint: `biome check` without `--write --unsafe`. (F.09)
- F5 Generated: `frontend/src/client/**` (`scripts/generate-client.sh`, which also runs the writing lint), `routeTree.gen.ts`, `backend/app/email-templates/*.html` (from `packages/react-email`). (F.12, F.22)
- F6 Push to `master` → `deploy.yml` runs migrations against the production DB, then `fastapi deploy`. (F.23)
- F7 Only org members may change `pyproject.toml` / `uv.lock`. (F.17)
- F8 mypy strict; no `print` (ruff T201); coverage ≥ 90 %. (F.14, F.18)
- F9 `.claude/skills/{fastapi,sqlmodel}` are symlinks into `.venv`; they work only after `uv sync`. (F.26, F.27)
- F10 Tracked `.env` holds dev defaults only; deploy secrets are in CI. (F.25)
- F11 Big changes need a GitHub Discussion first. (F.16)
- F12 `scripts/prestart.sh` runs `alembic upgrade head` and seeds data in whatever DB `DATABASE_URL` points at. Needs approval. (F.03)
- F13 After a model change: `uv run alembic revision --autogenerate -m "..."`, then commit the generated revision. (F.13, F.19)
- F14 Playwright tests need a running stack (`docker compose up -d --wait backend`). (F.06)
- F15 `deploy-docker-compose.yml` is a manual workflow (`workflow_dispatch`) on a self-hosted runner. (F.24)
- F16 zizmor checks every change to `.github/workflows/` (pre-commit and CI). (F.20)
- F17 Low-effort AI-generated PRs and comments are closed. (F.29)

**P: pocketbase**
- P1 Commands: `make test`, `make lint`; run with `cd examples/base && go run main.go serve` (writes `pb_data/`); UI dev `cd ui && npm run dev`. (P.01, P.02, P.04, P.05)
- P2 After UI changes, run `cd ui && npm run build` (formats source, rebuilds `ui/dist`) and commit `ui/dist`. (P.06, P.13, P.15)
- P3 `types.d.ts` is generated by `make jstypes`. (P.07, P.16)
- P4 `tests/data/*.db` is the shared test fixture; tests copy it to a temp dir. Don't modify it casually. (P.14)
- P5 Pushing a `v*` tag publishes a release. (P.17)
- P6 PRs are limited to collaborators; LLM contributions aren't accepted. (P.19)
- P7 Format with `gofmt` + `goimports`; the linter set is fixed in `golangci.yml`. (P.11)
- P8 Tests use Go's standard `testing` package (no third-party test framework). (P.09)
- P9 One branch from `master` per fix or feature. (P.12)
- P10 Releases run in CI only; goreleaser's `before` hook runs `go mod tidy`, which can rewrite `go.mod` / `go.sum`. (P.08)
- P11 `make test-report` writes `coverage.out` and opens a browser. (P.03)

**M: maybe**
- M1 Commands: `bin/rails test` (`path:line` for one test); `bin/brakeman --no-pager`; `bin/importmap audit`; dev `bin/dev`. (M.02, M.03, M.07)
- M2 Use `Current.user` / `Current.family`, never `current_user` / `current_family`. (M.09)
- M3 Minitest + fixtures (2–3 per model), mocha, VCR. Never RSpec or factories. (M.10, M.11)
- M4 Business logic in `app/models` (no `app/services`); concerns and POROs. (M.14)
- M5 Hotwire first: Turbo frames, declarative Stimulus, ViewComponent vs partial rules. (M.15)
- M6 Tailwind functional tokens; `icon` helper, never `lucide_icon`; no new design-system styles without permission. (M.16, M.17)
- M7 Hardcode English strings (ignore i18n). (M.18)
- M8 Don't run `rails server`, `touch tmp/restart.txt` or `rails credentials`. (M.31)
- M9 `POSTGRES_DB` overrides the test DB name; make sure it's unset before running tests. (M.23)
- M10 Push to `main` or a `v*` tag publishes the Docker image to ghcr.io; `workflow_dispatch` can publish any ref. (M.27, M.28)
- M11 Generated or pinned: `db/schema.rb` (by migrations), `vendor/javascript/*` (by `bin/importmap`). (M.25, M.26)
- M12 `bin/rails test:db` resets the test DB. (M.04)
- M13 `bin/setup` installs gems, prepares the DB, clears logs and restarts the app. Needs approval. (M.01)
- M14 Check-only lint: `bin/rubocop`, `bundle exec erb_lint ./app/**/*.erb` (both without `-a`), `npm run lint`, `npm run format:check`. The pre-PR forms in CLAUDE.md use `-a` and write. (M.05, M.06)
- M15 (derived, see M.30) Re-recording VCR cassettes calls the real Plaid (sandbox), Stripe, OpenAI and Synth APIs. Needs approval. (M.29, M.30)
- M16 Tests only for critical and important code paths; test query output and command calls, not internals. (M.12, M.13)

Dropped as restatements of global rules (each also listed in Appendix A): M "do not automatically run
migrations" (M.24 → G3), M "minimize dependencies" (M.19 → G3), M "read the conventions first" (M.21 → G1),
M "stay within scope" (M.22 → G4), F "keep PRs focused" (F.15 → G4), "run all checks before a PR"
(F.15, P.10, M.20 → G5), and "add or update tests with changes" (F.15, P.09 → G12).

## Universal safety rules found in discovery

G6, G7, G8, G9, G10 and G11 go beyond foundry's current hooks. Before discovery, foundry enforced H1–H10
(destructive deletes, git history, pipe-to-shell, secrets). None of them covers the database,
generated-file or command-side-effect risks. H3 (no direct push to `main` / `master`) happens to block
F's and M's branch deploy triggers, but not tag pushes (P.17, M.27) or manual workflows (F.24, M.28).

| Risk | F | P | M |
|---|---|---|---|
| Tests write to a non-isolated DB | **Yes** (dev DB, deletes rows; F.21) | No (temp copy; P.14) | **Conditional** (`POSTGRES_DB`; M.23) |
| A "lint", "build", "setup" or "generate" command rewrites files or state | **Yes** (F.08, F.12) | **Yes** (P.06) | **Yes** (M.01, M.05) |
| Committed generated files | **Yes** (F.22) | **Yes** (P.15, P.16) | **Yes** (M.25, M.26) |
| Push or tag deploys or publishes | **Yes** (prod migrations; F.23) | **Yes** (P.17) | **Yes** (M.27) |
| Repo restricts AI contributions | **Yes** (F.29) | **Yes** (P.19) | No (M.37) |

## What this changes in foundry today

| Current location | Rule | New layer | Follow-up |
|---|---|---|---|
| `templates/CLAUDE.md.tmpl:14` "Plan first when a change touches more than 2 files" | G2 | Global (decision 6) | Remove from the template (S5T2) |
| `templates/CLAUDE.md.tmpl:17` "Run `/verify` before committing" | G5 | Global | Remove from the template (S5T2) |
| `templates/CLAUDE.md.tmpl:15` "write a failing test first" | K9 | Skill | Move to the new `testing` skill |
| `templates/CLAUDE.md.tmpl:16` "Conventional Commits" | K8 | Skill | Project file only if the repo mandates it (S5T2) |
| `skills/commit/SKILL.md:3` (description) and `:27-36` ("Write a Conventional Commit") | K8 | Skill | Detect the repo's convention (CONTRIBUTING, recent `git log`); fall back to Conventional Commits only if there is none (S5T2) |
| `skills/commit/SKILL.md` step 2 | K12 | Skill | Add the regenerate-generated-files check (S5T2) |
| `packs/python/rules/python.md:14-15` "Don't add a dependency without saying so" | G3 | Global | Remove from the pack |
| no global file exists | G1–G12 | Global | Setup command writes `~/.claude/rules/foundry.md` (S5T2/S5T4). Draft and cost: Appendix B (16 lines, est. 390–450 tokens) |
| hooks run only where the plugin is enabled; deny rules only in bootstrapped repos | H1–H10 | Global (enforced, decision 7) | Decide whether to recommend a user-scope install and/or have setup write the deny rules to `~/.claude/settings.json` (S5T4) |
| `packs/python/hooks/ruff_on_edit.py` runs `ruff check --fix` + `ruff format` on every edited `.py` file | K16 | Skill (pack) | Run only when the project configures ruff (`[tool.ruff]` or `ruff.toml`), so it can't reformat a repo that doesn't use it (S5T2) |
| no `testing` skill exists | K9, K10 | Skill | New `testing` skill; logged in the decisions.md Backlog until it is ticketed |
| G8 is prose only | G8 | Global | Optional hook that blocks edits to "generated / do not edit" files (D-031); logged in the decisions.md Backlog |
| bootstrap: no DB, generated-file, command-side-effect or deploy-trigger checks | G6–G9 facts | Project | Discovery must record F2/F5/F6/F12-style facts (S5T3) |

## Classification decisions

Logged as D-027 to D-034 in [decisions.md](decisions.md). The tech lead confirmed each one in the
[sign-off](#tech-lead-sign-off) below (2026-12-07).

1. **Migrations (K11) are a Skill, not Global** (D-027). The workflow appears in all three repos, but it
   only matters for schema work. The dangerous part, running migrations without approval, is already
   Global (G3). Keeping the rest out of the global file saves tokens in every session.
2. **Stack packs (K13, K14, K16) are part of the Skill layer** (D-028). They are path-scoped and load on
   demand, which is how skills behave. That keeps the model at three layers, as S5 defines.
3. **Delivering the global layer** (D-029). A plugin can't put the G rules in context by itself. The
   plugins reference ("Standard layout") says: "A `CLAUDE.md` at the plugin root isn't loaded as
   context". The hooks reference lists no plugin install or update event. Options:

   | Option | Scope | Assessment |
   |---|---|---|
   | **A. Setup command writes `~/.claude/rules/foundry.md`** (accepted) | Every project on the machine. Memory docs ("User-level rules"): "Personal rules in `~/.claude/rules/` apply to every project on your machine." | foundry owns a separate file, so the user's own `~/.claude/CLAUDE.md` is never edited, and updating or removing foundry's rules replaces one file. It's plain text the user can read. Nothing needs to run at session start (no Python, no Git Bash). It loads every session: the memory docs say "Rules without `paths` frontmatter are loaded at launch with the same priority as `.claude/CLAUDE.md`." |
   | B. Setup command merges into `~/.claude/CLAUDE.md` | Same as A | Works, but foundry would edit a file the user owns, which makes updates and removal harder. |
   | C. SessionStart hook that prints the rules | Wherever the plugin is enabled: the **same scope as the H hooks**, so every project on the machine with a user-scope install | **Not rejected on scope.** Weaker than A because on Windows the hook needs Git Bash (D-001) and a failing hook drops the rules silently, and the rules don't show up in the user's memory files. The fallback if A is rejected. |
   | D. Plugin output style with `force-for-plugin` | Wherever the plugin is enabled | Output-styles docs: `force-for-plugin` "Overrides the user's `outputStyle` setting". Losing the built-in coding instructions isn't the objection, since `keep-coding-instructions: true` keeps them. Overriding the user's own style is. Rejected. |

   An earlier draft also said a plugin's `settings.json` keeps only `agent` and `subagentStatusLine`. The
   current plugins reference doesn't say that, so the claim is removed; the decision doesn't depend on
   it. The exact command is S5T2/S5T4 scope.

   **Precedence.** User rules don't override project rules. The memory docs: "Claude Code loads
   user-level rules before project rules … Neither set overrides the other: if a user rule and a project
   rule conflict, Claude may follow either one, so keep the two consistent." So the layers must not
   conflict by construction: the global file says to follow the project's CLAUDE.md where it is more
   specific (Appendix B), global rules defer to the repo where repos differ (as G12 does), and bootstrap
   (S5T3) must not write a project line that contradicts a global rule.
4. **Project file length** (D-030): S5's 150 lines is the hard cap, and bootstrap's 80 lines stays the
   target. Shorter is cheaper on every turn. Applied in S5T3.
5. **Enforcing G8 with a hook** (D-031) that blocks edits to files marked "generated / do not edit" is a
   good idea, but it isn't needed to define the layers. Left as a follow-up; G8 stays a written rule for now.
6. **G1 and G2 don't cleanly pass the Global test** (D-033). G1 (explore first) passes neither (a) nor
   (b): only M states it, and for F and P it's an inference. It stays Global because every other rule
   depends on having read the repo. The alternative was to leave exploring to `bootstrap` (K1) and
   `plan-feature` (K3). G2 (plan and wait) is stated only by F (F.16, and only for big changes), and
   skipping a plan is easy to undo. But the ticket itself names "planning before implementing" as an
   example of a Global rule, and it's a working agreement between the user and Claude rather than a
   repo fact. The template already puts it in every bootstrapped repo, and moving it to the global file
   takes it out of each project file. The alternative was to keep it only in `plan-feature` (K3).
   Confirmed by the tech lead.
7. **H1–H10 are Global-layer rules** (D-034). They are stack-independent and pass test (b), so they sit in
   the Global layer, enforced by hooks and deny rules instead of prompt lines. Their *delivery* is
   narrower today (plugin and project scope, listed under the H table), and widening it is S5T4. This
   keeps S5 at three layers: "enforced" describes a mechanism, not a fourth layer.

The two-part Global test itself is D-032.

## Appendix A: inventory

Every rule or fact in the three discovery records, plus foundry's own rules, with where it went.

- **Layer** is the one layer each row is assigned to: Global, Global (enforced), Skill, Project,
  Global (dropped) or context.
- **Home** is the entry that holds it. A row can have more than one home only within a single layer:
  X.22 splits into K14 and K10, X.29 into four H rules.
- **Evidence for** lists rules the fact supports without being placed in them.
- **Global (dropped)** means the repo's statement only restates a global rule, so no project line is
  written for it (the split rule).
- **context** means it informs a skill or the map but isn't a rule anywhere.

**F: full-stack-fastapi-template**

| ID | Short form | Layer | Home | Evidence for |
|---|---|---|---|---|
| F.01 | `uv sync` / `bun install` | Project | F1 | — |
| F.02 | dev stack commands | Project | F1 | — |
| F.03 | `prestart.sh` migrates and seeds | Project | F12 | G6 |
| F.04 | backend test command | Project | F1 | — |
| F.05 | `test.sh` / `test-local.sh` run `down -v` | Project | F3 | G6 |
| F.06 | Playwright needs a running stack | Project | F14 | — |
| F.07 | backend lint is check-only | Project | F1 | — |
| F.08 | `bun run lint` writes | Project | F1 | G6 |
| F.09 | check-only Biome form (derived) | Project | F4 | — |
| F.10 | `format.sh` writes | Project | F1 | — |
| F.11 | pre-commit writes and regenerates the client | Project | F1 | G6, K12 |
| F.12 | `generate-client.sh` rewrites the client, then lints | Project | F5 | G6, G8, K12 |
| F.13 | `alembic revision --autogenerate` | Project | F13 | K11 |
| F.14 | mypy strict, ruff T201 | Project | F8 | — |
| F.15 | CONTRIBUTING PR list (4 items) | Global (dropped) | G4, G5, G12 | K4 |
| F.16 | Discussion first for big changes | Project | F11 | G2, K6 |
| F.17 | dependency files restricted | Project | F7 | G3 |
| F.18 | coverage ≥ 90 % | Project | F8 | — |
| F.19 | commit generated Alembic revisions | Project | F13 | K11, G1 |
| F.20 | zizmor on workflows | Project | F16 | G3, K5 |
| F.21 | tests write to the dev DB | Project | F2 | G7 |
| F.22 | generated client, route tree, email templates | Project | F5 | G8, G1 |
| F.23 | push to `master` deploys and migrates prod | Project | F6 | G9 |
| F.24 | manual `deploy-docker-compose.yml` | Project | F15 | G9 |
| F.25 | tracked `.env` with dev defaults | Project | F10 | G11 |
| F.26 | `.claude/skills` symlinks | Project | F9 | — |
| F.27 | `library-skills` manages them | Project | F9 | — |
| F.28 | no CLAUDE.md / AGENTS.md | context | — | K1 |
| F.29 | low-effort AI PRs closed | Project | F17 | G10 |

**P: pocketbase**

| ID | Short form | Layer | Home | Evidence for |
|---|---|---|---|---|
| P.01 | `go run main.go serve` writes `pb_data/` | Project | P1 | G6 |
| P.02 | `make test` | Project | P1 | — |
| P.03 | `make test-report` writes `coverage.out` | Project | P11 | G6 |
| P.04 | `make lint` | Project | P1 | — |
| P.05 | UI dev commands | Project | P1 | — |
| P.06 | UI build reformats source and rewrites `ui/dist` | Project | P2 | G6 |
| P.07 | `make jstypes` | Project | P3 | — |
| P.08 | goreleaser runs `go mod tidy` | Project | P10 | — |
| P.09 | standard `testing`; tests are a "good idea" | Project | P8 | G12 |
| P.10 | lint is a "good idea" | Global (dropped) | G5 | — |
| P.11 | `gofmt` + `goimports`, fixed linter set | Project | P7 | — |
| P.12 | one branch per fix or feature | Project | P9 | G4 |
| P.13 | build UI after changes | Project | P2 | G1, K12 |
| P.14 | tests use an isolated temp copy | Project | P4 | G7 |
| P.15 | `ui/dist` committed, CI checks it | Project | P2 | G8, K12 |
| P.16 | `types.d.ts` generated | Project | P3 | G8 |
| P.17 | `v*` tag publishes a release | Project | P5 | G9 |
| P.18 | no AI instruction files | context | — | K1 |
| P.19 | PRs disabled for non-collaborators; no LLM contributions | Project | P6 | G10 |
| P.20 | Go migration files in `migrations/` | Skill | K11 | — |

**M: maybe**

| ID | Short form | Layer | Home | Evidence for |
|---|---|---|---|---|
| M.01 | `bin/setup` mutates and restarts | Project | M13 | G6 |
| M.02 | `bin/dev` | Project | M1 | — |
| M.03 | `bin/rails test` | Project | M1 | — |
| M.04 | `test:db` resets the test DB | Project | M12 | G6 |
| M.05 | pre-PR lint uses `-a` | Project | M14 | G6 |
| M.06 | check-only lint forms | Project | M14 | — |
| M.07 | brakeman, `importmap audit` | Project | M1 | K5 |
| M.08 | `db:migrate` / `rollback` / `seed` | Skill | K11 | G3 |
| M.09 | `Current.user` | Project | M2 | — |
| M.10 | Minitest + fixtures | Project | M3 | — |
| M.11 | mocha, VCR | Project | M3 | K10 |
| M.12 | tests for critical paths only; "as you go, when required" | Project | M16 | G12 |
| M.13 | test boundaries | Project | M16 | K10 |
| M.14 | logic in `app/models` | Project | M4 | — |
| M.15 | Hotwire, ViewComponent, Stimulus | Project | M5 | — |
| M.16 | Tailwind tokens, `icon` helper | Project | M6 | — |
| M.17 | no new design-system styles | Project | M6 | — |
| M.18 | hardcode English | Project | M7 | — |
| M.19 | minimize dependencies | Global (dropped) | G3 | — |
| M.20 | all checks before a PR | Global (dropped) | G5 | — |
| M.21 | read the conventions first | Global (dropped) | G1 | — |
| M.22 | stay within the scope of work | Global (dropped) | G4 | K4 |
| M.23 | `POSTGRES_DB` decides the test DB | Project | M9 | G7 |
| M.24 | no automatic migrations | Global (dropped) | G3 | K11 |
| M.25 | `db/schema.rb` generated | Project | M11 | G8 |
| M.26 | `vendor/javascript/*` pinned by importmap | Project | M11 | G8 |
| M.27 | push `main` / `v*` tag publishes an image | Project | M10 | G9 |
| M.28 | `workflow_dispatch` publishes any ref | Project | M10 | G9 |
| M.29 | Plaid sandbox, VCR secret filters | Project | M15 | G11, K10 |
| M.30 | re-recording cassettes calls real APIs | Project | M15 | K10 |
| M.31 | no `rails server` / `restart.txt` / `credentials` | Project | M8 | G3 |
| M.32 | CLAUDE.md is 272 lines | context | — | K2 |
| M.33 | 9 `.mdc` files, 6 always applied | context | — | K2 |
| M.34 | `general-rules.mdc` duplicates CLAUDE.md | context | — | K2 |
| M.35 | Prisma example in a Rails repo | context | — | K2 |
| M.36 | meta-rule file | context | — | K2 |
| M.37 | no AI-contribution restriction | context | — | G10 (risk table: "No") |

**X: foundry's own rules**

| ID | Rule | Source | Layer | Home |
|---|---|---|---|---|
| X.01 | block recursive force-delete of root / home / project | `hooks/scripts/guard_bash.py` (`rm`) | Global (enforced) | H1 |
| X.02 | block force push | `guard_bash.py` (`force_push`) | Global (enforced) | H2 |
| X.03 | block direct push to `main` / `master` | `guard_bash.py` (`push_main`) | Global (enforced) | H3 |
| X.04 | block `git reset --hard origin/*` | `guard_bash.py` (`reset_origin`) | Global (enforced) | H4 |
| X.05 | block `git clean -fdx` | `guard_bash.py` (`clean_fdx`) | Global (enforced) | H5 |
| X.06 | block download piped into a shell | `guard_bash.py` (`pipe_shell`) | Global (enforced) | H6 |
| X.07 | block shell reads of `.env*` | `guard_bash.py` (`read_env`) | Global (enforced) | H7 |
| X.08 | block edits to `.env*` | `hooks/scripts/protect_paths.py` | Global (enforced) | H8 |
| X.09 | block edits to keys, certs, `secrets/`, `.git/` | `protect_paths.py` | Global (enforced) | H9 |
| X.10 | deny `Read(./.env)`, `Read(./.env.*)` | `templates/settings.base.json` | Global (enforced) | H7 |
| X.11 | deny `Read(./secrets/**)` | `templates/settings.base.json` | Global (enforced) | H10 |
| X.12 | deny `git push --force *` (Bash + PowerShell) | `templates/settings.base.json` | Global (enforced) | H2 |
| X.13 | deny `rm -rf *`, `Remove-Item -Recurse -Force *` | `templates/settings.base.json` | Global (enforced) | H1 |
| X.14 | "Plan first when a change touches more than 2 files" | `templates/CLAUDE.md.tmpl:14` | Global | G2 |
| X.15 | "write a failing test first" | `templates/CLAUDE.md.tmpl:15` | Skill | K9 |
| X.16 | Conventional Commits | `templates/CLAUDE.md.tmpl:16` | Skill | K8 |
| X.17 | "Run `/verify` before committing" | `templates/CLAUDE.md.tmpl:17` | Global | G5 |
| X.18 | "Write a Conventional Commit" | `skills/commit/SKILL.md:3`, `:27-36` | Skill | K8 |
| X.19 | never stage `.env*`, keys, `secrets/` | `skills/commit/SKILL.md:15-17` | Global | G11 |
| X.20 | don't add a dependency without saying so | `packs/python/rules/python.md:14-15` | Global | G3 |
| X.21 | Python conventions | `packs/python/rules/python.md:7-13` | Skill | K13 |
| X.22 | pytest conventions; no real network or secrets | `packs/python/rules/testing.md:7-10` | Skill | K14 (pytest style), K10 (no network or secrets) |
| X.23 | "write the failing test first" | `packs/python/rules/testing.md:11` | Skill | K9 |
| X.24 | `plan-feature`, `review-diff`, `threat-model`, `system-design`, `product-brief` | `skills/*/SKILL.md` | Skill | K3–K7 |
| X.25 | `bootstrap` | `skills/bootstrap/SKILL.md` | Skill | K1 |
| X.26 | `verify` (pack skill) | `packs/python/skills/verify/SKILL.md` | Global | G5 |
| X.27 | `ruff check --fix` + `ruff format` on each edited `.py` file | `packs/python/hooks/ruff_on_edit.py` (PostToolUse, via `packs/python/settings.json`) | Skill | K16 |
| X.28 | `audit`: ask about cost first, then run specialist subagents in parallel | `skills/audit/SKILL.md` | Skill | K15 |
| X.29 | the same deny rules as X.10–X.13 | `packs/python/settings.json` | Global (enforced) | H1, H2, H7, H10 |
| X.30 | rendered project `CLAUDE.md` ≤ 80 lines (the script refuses more) | `skills/bootstrap/reference.md:31`, `skills/bootstrap/SKILL.md:63` | Skill | K1 (target in D-030) |

## Appendix B: draft global file and token cost

Draft of `~/.claude/rules/foundry.md` for S5T2 (the G IDs are for review and would be removed):

```markdown
# Working rules (foundry global layer)

These apply in every repository. The project's CLAUDE.md adds that repo's facts; where it is more specific than a rule here, follow it.

- G1 Explore first: read the README, CONTRIBUTING, any AI instructions (CLAUDE.md, AGENTS.md, `.cursor/rules`) and the code you will touch before changing anything.
- G2 For anything beyond a small fix, propose a plan and wait for approval before implementing.
- G3 Ask before: deleting files; adding, upgrading or removing dependencies; changing CI, workflow, build or config files; running migrations; touching credentials.
- G4 Keep edits minimal and in scope. No drive-by refactors or reformatting.
- G5 Before saying you're done, run the project's tests, lint and type-check in check-only form. Report failures as failures.
- G6 Know what a command writes before you run it. Scripts called lint, build, setup, test or generate may rewrite files, reset databases, delete volumes or start servers. Prefer check-only forms; otherwise ask.
- G7 Before running tests, check which database they write to. If it isn't an isolated test database, stop and ask.
- G8 Never hand-edit generated files (look for "generated" or "do not edit" headers). Find the generator and run it, with approval if it writes anything else.
- G9 Find what triggers a deploy or release (branch pushes, tags, manual workflows) before pushing, merging or tagging. Never push, tag or publish without approval.
- G10 Opening PRs or issues, commenting and publishing need approval. Follow the repo's policy on AI contributions.
- G11 Never read, print or commit secrets. A tracked `.env` is not proof that it is safe or current.
- G12 When you change behavior, add or update tests that cover it, to the extent the repo's testing policy asks.
```

**Size:** 16 lines, 291 words, 1,788 characters.
**Token estimate: ~390–450 tokens.** That's words × 1.33 (387) and characters ÷ 4 (447). No tokenizer was run.

**Budget:** the file loads in **every session on the machine**, including projects that don't use
foundry. So it comes *on top of* the 743-token plugin overhead measured in D-015 rather than inside it:
about 1,130–1,190 tokens in a foundry project, against the 2,000 budget. Removing the template's
Workflow lines (G2, G5, K8, K9) saves a little in each bootstrapped project.

**Overlap with Claude Code's built-in instructions.** The output-styles docs say the built-in software
engineering instructions cover "how to scope changes, write comments, and verify work". G4 and the
general half of G5 partly repeat them. They stay because both are named in the ticket or every
repo (test (a)), and G5 adds what the built-in text doesn't: check-only forms and reporting failures as
failures. If the S5T2 measurement comes in over budget, G4 is the first line to cut.

**To measure in S5T2:** run paired `claude -p "Reply with OK." --output-format json` sessions with and
without the file, as `evals/measure_overhead.py` does for the plugin, and compare the input-token
medians. This wasn't run here, because each run uses the subscription's usage limit (D-021).

## Tech-lead sign-off

| | |
|---|---|
| Reviewer | Arshad Mughal (tech lead) |
| Date | 2026-12-07 |
| Global test (D-032) | ☑ confirmed ☐ overruled: |
| D-027 Migrations as Skill | ☑ confirmed ☐ overruled: |
| D-028 Packs in Skill layer | ☑ confirmed ☐ overruled: |
| D-029 Global delivery via `~/.claude/rules/foundry.md` | ☑ confirmed ☐ overruled: (layers must not conflict, see "Precedence" under decision 3) |
| D-030 Project file length | ☑ confirmed ☐ overruled: |
| D-031 G8 hook as follow-up | ☑ confirmed ☐ overruled: (logged in the decisions.md Backlog) |
| D-033 G1 and G2 stay Global | ☑ confirmed ☐ overruled: (G2 is named by the ticket as a Global example) |
| D-034 H1–H10 are Global (enforced) | ☑ confirmed ☐ overruled: |

**Acceptance criteria (S5T1)**

- [x] Discovery has been completed on at least 2 repositories with different stacks (three: Python/TypeScript, Go, Ruby on Rails).
- [x] Every rule is assigned to exactly one layer (Appendix A, **Layer** column).
- [x] The layer map is reviewed by the tech lead (this sign-off).
