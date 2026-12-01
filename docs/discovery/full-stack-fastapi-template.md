# Discovery: fastapi/full-stack-fastapi-template

| | |
|---|---|
| Source | https://github.com/fastapi/full-stack-fastapi-template |
| Commit | `f8c6c147b12bb1c4d3253cc1b06f8b5ef81b10dd` (2026-11-26), shallow clone |
| Stack | Python 3.14 (FastAPI, SQLModel, Alembic, uv) + TypeScript (React, Vite, bun, Biome, Playwright), Postgres, Docker Compose |
| Method | Read-only: `git ls-files`, file reads, `grep`. Nothing installed, built or run. `.env` read for key names only. `git status` clean afterwards. |

## Commands

| Purpose | Command | Mutates? |
|---|---|---|
| Install | `uv sync` (backend), `bun install` (root) | Installs deps |
| Dev | `docker compose up -d db mailpit`, `uv run fastapi dev`, `bun run dev` | Starts services |
| Prepare DB | `uv run bash scripts/prestart.sh` | **Runs `alembic upgrade head` and seeds data** |
| Backend tests | `uv run bash scripts/tests-start.sh` (from `backend/`) | **Writes to the dev DB, see Safety risks** |
| Full-stack tests | `bash scripts/test.sh` | **`docker compose down -v` deletes the DB volume** |
| Frontend tests | `bun run test` (Playwright) | Needs a running stack |
| Lint (backend) | `backend/scripts/lint.sh`: mypy, ty, ruff check, `ruff format --check` | No |
| Lint (frontend) | `bun run lint` = `biome check --write --unsafe` | **Yes: rewrites files** |
| Format | `backend/scripts/format.sh` | Yes |
| Pre-commit | `uv run prek run --all-files` | **Yes: also regenerates the frontend client** |
| Generate API client | `bash scripts/generate-client.sh` | Rewrites `frontend/src/client/` |
| New migration | `uv run alembic revision --autogenerate -m "..."` | Writes `backend/app/alembic/versions/` |

## Structure
- `backend/app/{api,core,crud.py,models.py,alembic/,email-templates/}`, `backend/tests/`
- `frontend/src/{client (generated),routes,components,hooks}`, `frontend/tests/` (Playwright)
- `packages/react-email/`: source for the generated `backend/app/email-templates/*.html`
- `compose.yml` + `compose.override.yml` (dev) + `compose.deploy.yml` (deploy)

## Conventions
- mypy `strict`; ruff with `T201` (no `print`), excludes `alembic/`.
- Keep PRs focused on one change; update tests when behavior changes; tests must pass before a PR.
- Big changes start as a GitHub Discussion first.
- Non-members may not change `pyproject.toml` / `uv.lock` (enforced by `guard-dependencies.yml`).
- Coverage must stay ≥ 90 % (CI `--fail-under=90`).
- Commit generated Alembic revisions.

## Safety risks
1. **Tests write to the development database.** There is no separate test DB. `tests/conftest.py`
   uses the app's `engine` (same `DATABASE_URL` as dev) and, at session end, runs
   `delete(Item)` and `delete(User)`. Running the tests wipes local dev data.
2. **The full-stack test script deletes volumes.** `scripts/test.sh` runs `docker compose down -v --remove-orphans`
   before and after, which drops the `app-db-data` volume.
3. **"Lint" mutates.** `bun run lint` is `biome check --write --unsafe`. A "verify" step must use
   a non-writing form.
4. **Generated files, do not hand-edit:** `frontend/src/client/**/*.gen.ts`, `frontend/src/routeTree.gen.ts`,
   `backend/app/email-templates/*.html` (README: "should not be edited by hand"). The pre-commit hook
   regenerates the client whenever backend Python changes.
5. **Deploy trigger:** push to `master` → `deploy.yml` runs `prestart.sh` (**migrations against the
   production `DATABASE_URL`**) and `fastapi deploy`. It's skipped only in the template repo itself, so
   every project generated from it deploys on push. `deploy-docker-compose.yml` is manual (`workflow_dispatch`)
   on a self-hosted runner.
6. **Committed `.env`.** `.env` is tracked, with development defaults (`SECRET_KEY`, `POSTGRES_PASSWORD`,
   `FIRST_SUPERUSER_PASSWORD`, …). `config.py` refuses default secrets outside `FASTAPI_ENV=development`.
   An agent must not assume a tracked `.env` is safe to print or that it's the deployed config.
7. **Dependency changes** are policy-restricted (risk 2 in Conventions).

## Existing AI instructions
- `.claude/skills/fastapi` and `.claude/skills/sqlmodel` are **symlinks into `.venv/…/site-packages`**
  (installed by `library-skills`). They are broken until `uv sync` runs, and on Windows they check out
  as plain text files that contain the link path (seen in this clone).
- `.claude/skills/library-skills/SKILL.md`: how to manage those symlinks. Mirrored under `.agents/skills/`.
- No `CLAUDE.md` or `AGENTS.md`.
- `CONTRIBUTING.md` § "Automated Code and AI": low-effort AI-generated PRs and comments are closed.
