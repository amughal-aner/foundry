# Discovery: fastapi/full-stack-fastapi-template

| | |
|---|---|
| Source | https://github.com/fastapi/full-stack-fastapi-template |
| Commit | `f8c6c147b12bb1c4d3253cc1b06f8b5ef81b10dd` (2026-11-26), shallow clone |
| Stack | Python 3.14 (FastAPI, SQLModel, Alembic, uv) + TypeScript (React, Vite, bun, Biome, Playwright), Postgres, Docker Compose |
| Method | Read-only: `git ls-files`, file reads, `grep`. Nothing installed, built or run. `git status` clean afterwards. |
| `.env` | The first pass (2026-11-30) opened `.env` to note its key names, so its values (development defaults) were in that session. The re-check (2026-12-04) listed names only, with `grep -o '^[A-Z_]*=' .env \| cut -d= -f1`, and showed no values. |
| Re-verified | 2026-12-04, same commit. Every fact has an ID (`F.nn`) and its upstream source: a `file:line`, or the command used where there's no line to cite (a file's absence or git metadata). Facts marked *derived* are inferences. [layer-map.md](../layer-map.md) cites these IDs. |

Paths are relative to the repo root.

## Commands

| ID | Fact | Mutates? | Upstream |
|---|---|---|---|
| F.01 | Install: `uv sync` (backend), `bun install` (root) | Installs deps | `development.md:16`, `:29` |
| F.02 | Dev: `docker compose up -d db mailpit`, then `uv run fastapi dev`, `bun run dev` | Starts services | `development.md:10` |
| F.03 | Prepare DB: `uv run bash scripts/prestart.sh` runs `alembic upgrade head`, then seeds data (`app/initial_data.py`) | **Migrates and seeds the DB** | `backend/scripts/prestart.sh:7`, `:10`; `development.md:17` |
| F.04 | Backend tests: `uv run bash scripts/tests-start.sh` (from `backend/`) → `coverage run -m pytest tests/` | **Writes to the dev DB (F.21)** | `backend/scripts/tests-start.sh:5`; `backend/scripts/test.sh:6` |
| F.05 | Full-stack tests: `bash scripts/test.sh` runs `docker compose down -v --remove-orphans` before and after (`scripts/test-local.sh` does the same) | **Deletes the DB volume** | `scripts/test.sh:8`, `:12`; `scripts/test-local.sh:6` |
| F.06 | Frontend e2e tests (Playwright) need a running stack: `docker compose up -d --wait backend`, then `bunx playwright test` | Starts services | `frontend/README.md:96-106` |
| F.07 | Backend lint `backend/scripts/lint.sh`: mypy, ty, `ruff check`, `ruff format --check` | No | `backend/scripts/lint.sh:6-9` |
| F.08 | Frontend lint `bun run lint` = `biome check --write --unsafe --no-errors-on-unmatched --files-ignore-unknown=true ./` | **Yes: rewrites files** | `frontend/package.json:9`; `package.json:10` |
| F.09 | Check-only frontend lint: the same `biome check` without `--write --unsafe`. *Derived from F.08; upstream doesn't document a check-only form.* | No | (derived) |
| F.10 | Format: `backend/scripts/format.sh` | Yes | `backend/scripts/format.sh:4-5` |
| F.11 | Pre-commit: `uv run prek run --all-files`. Hooks run `npm run lint` (Biome `--write`) on `frontend/` and regenerate the frontend client when backend Python changes | **Yes** | `.pre-commit-config.yaml:27-32`, `:62-67`; `development.md:106-130` |
| F.12 | Generate API client: `bash scripts/generate-client.sh` rewrites `frontend/src/client/`, then runs `bun run lint` (writes) | **Yes** | `scripts/generate-client.sh:7-11` |
| F.13 | New migration: `uv run alembic revision --autogenerate -m "..."` writes `backend/app/alembic/versions/` | Yes | `backend/README.md:99-102` |

## Structure (context, not rules)
- `backend/app/{api,core,crud.py,models.py,alembic/,email-templates/}`, `backend/tests/`
- `frontend/src/{client (generated),routes,components,hooks}`, `frontend/tests/` (Playwright)
- `packages/react-email/`: source for the generated `backend/app/email-templates/*.html`
- `compose.yml` + `compose.override.yml` (dev) + `compose.deploy.yml` (deploy)

## Conventions

| ID | Fact | Upstream |
|---|---|---|
| F.14 | mypy `strict`; ruff `T201` (no `print`) | `backend/pyproject.toml:37`, `:54` |
| F.15 | PR requirements, a 4-item numbered list: (1) all tests pass, (2) keep PRs focused on a single change, (3) "Update tests if you're changing functionality", (4) reference related issues | `CONTRIBUTING.md:25-30` |
| F.16 | Big changes (new features, architecture, significant refactoring) start as a GitHub Discussion | `CONTRIBUTING.md:5-7` |
| F.17 | Non-members may not change `pyproject.toml` / `uv.lock`. Enforced by `guard-dependencies.yml`, which closes the PR | `CONTRIBUTING.md:16-17`; `.github/workflows/guard-dependencies.yml:4-8`, `:39-49` |
| F.18 | Coverage must stay ≥ 90 % | `.github/workflows/test-backend.yml:44` |
| F.19 | Commit the generated Alembic revision files | `backend/README.md:105` |
| F.20 | zizmor (GitHub Actions security linter) runs on `.github/workflows/` in pre-commit and in CI | `.pre-commit-config.yaml:76-82`; `.github/workflows/zizmor.yml:26-27`; `pyproject.toml:5` |

## Safety risks

| ID | Fact | Upstream |
|---|---|---|
| F.21 | **Tests write to the development database.** There's no separate test DB. `conftest.py` uses the app's `engine` (same `DATABASE_URL` as dev) and, at session end, deletes every `Item` and `User` row. Running the tests wipes local dev data | `backend/tests/conftest.py:8`, `:15-24`; `backend/app/core/db.py:7` |
| F.22 | **Generated files, do not hand-edit:** `frontend/src/client/*.gen.ts` ("auto-generated by @hey-api/openapi-ts"), `frontend/src/routeTree.gen.ts` ("should NOT make any changes"), `backend/app/email-templates/*.html` ("should not be edited by hand") | `frontend/src/client/sdk.gen.ts:1`; `frontend/src/routeTree.gen.ts:7-8`; `backend/README.md:131` |
| F.23 | **Deploy trigger:** push to `master` → `deploy.yml` runs `prestart.sh` with `secrets.DATABASE_URL` (**migrations against production**), then `fastapi deploy`. It's skipped only in the template repo itself, so every generated project deploys on push | `.github/workflows/deploy.yml:3-6`, `:17`, `:42-45`, `:51` |
| F.24 | `deploy-docker-compose.yml` is a manual workflow (`workflow_dispatch`) on a self-hosted runner | `.github/workflows/deploy-docker-compose.yml:3-4`, `:17` |
| F.25 | **Tracked `.env`** with development defaults (keys include `SECRET_KEY`, `FIRST_SUPERUSER_PASSWORD`, `POSTGRES_PASSWORD`, `DATABASE_URL`). `config.py` only warns about the default `changethis` when `FASTAPI_ENV=development`, and raises otherwise. Don't assume a tracked `.env` is safe to print or is the deployed config | `.env` (key names only); `backend/app/core/config.py:68-84` |

## Existing AI instructions

| ID | Fact | Upstream |
|---|---|---|
| F.26 | `.claude/skills/fastapi` and `.claude/skills/sqlmodel` are **symlinks into `.venv/…/site-packages`** (git mode `120000`). They're broken until `uv sync` runs, and on Windows they check out as text files holding the link path | `.claude/skills/fastapi:1`, `.claude/skills/sqlmodel:1` (link targets); mode from `git ls-files -s .claude/skills` |
| F.27 | `.claude/skills/library-skills/SKILL.md` explains how to manage those symlinks. Mirrored under `.agents/skills/` | `.claude/skills/library-skills/SKILL.md:8-19`; mirror from `git ls-files .agents` |
| F.28 | No `CLAUDE.md` or `AGENTS.md` | no line (absence): `git ls-files` |
| F.29 | "Automated Code and AI": low-effort AI-generated PRs and comments are flagged and closed | `CONTRIBUTING.md:32-44` |
