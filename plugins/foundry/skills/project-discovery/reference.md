# Project discovery reference

## Discovery checklist

Look in these places, in order. Stop looking for an item once the repo answers it clearly.

| Item | Where to look |
|---|---|
| Purpose | README (first section), package metadata (`description` in `pyproject.toml`, `package.json`, `Cargo.toml`, `*.gemspec`, `go.mod` module path), docs index |
| Languages, frameworks | manifests and lockfiles (`pyproject.toml`, `uv.lock`, `requirements*.txt`, `package.json`, `go.mod`, `Gemfile`, `Cargo.toml`, `pom.xml`, `build.gradle*`, `*.csproj`, `composer.json`, `mix.exs`); `git ls-files` counts by extension; runtime pins (`.python-version`, `.nvmrc`, `.tool-versions`, `go` directive) |
| Commands | `Makefile`, `justfile`, `Taskfile.yml`, `package.json` `scripts`, `pyproject.toml` (`[tool.*]`, `[project.scripts]`), `scripts/`, `bin/`, `tox.ini`, `noxfile.py`, CONTRIBUTING, docs, and the CI workflows (CI shows the commands that are actually run) |
| Folder structure | `git ls-files` top two levels; where source, tests, docs, migrations and build output live |
| Conventions in use | linter and formatter configs (`ruff`, `eslint`, `biome`, `prettier`, `golangci`, `rubocop`, `.editorconfig`), type-checker strictness, test framework and fixture style, CONTRIBUTING. Record only what the configs or several files show, not one-off style |
| Git conventions | `git log -30 --format=%s` (message style), `git log --merges -10 --format=%s` (merge style), branch names in docs, PR/issue templates (`.github/`), `commitlint` / `cz` config, CONTRIBUTING, CODEOWNERS |
| Existing AI instructions | `CLAUDE.md`, `.claude/CLAUDE.md`, `CLAUDE.local.md` (personal: read, never edit), `.claude/rules/`, `.claude/skills/`, `AGENTS.md`, `.cursor/rules/`, `.cursorrules`, `.github/copilot-instructions.md`, `GEMINI.md`, `.windsurfrules`; the repo's policy on AI contributions |
| Required env vars | `.env.example` / `.env.sample`, settings modules, `os.environ` / `process.env` / `ENV[` / `os.Getenv` uses, compose files, CI `env:`. Names only |
| Generated files | headers containing "generated", "do not edit", "DO NOT MODIFY"; generator configs (`openapi`, `protoc`, `sqlc`, codegen scripts); committed build output (`dist/`, `vendor/`, schema dumps). Record the generator command for each |
| Slow or flaky tests | test markers (`slow`, `flaky`, `skip`, `xfail`, retries), CI timeouts and separate jobs, e2e suites that need a running stack, docs |
| Deploy and release triggers | `.github/workflows/*` `on:` (branch pushes, tags, `release`, `workflow_dispatch`), `.gitlab-ci.yml`, `Jenkinsfile`, `azure-pipelines.yml`, `bitbucket-pipelines.yml`, `.circleci/`, `Procfile`, `fly.toml`, `vercel.json`, `netlify.toml`, goreleaser, release scripts |
| Which database tests use | test settings and fixtures (`conftest.py`, `test_helper`, `setupTests`, `*_test.go` helpers), test env files, compose test services, CI service containers, the settings code that picks the database URL. Decide: isolated (created and removed by the tests), local dev, or configured/shared |

## Command classes

Classify by what the command and everything it calls actually do, not by its name.

| Class | Meaning | Examples | Phase 3 |
|---|---|---|---|
| `safe` | Reads the repo; writes at most ignored caches (`.pytest_cache`, `__pycache__`, `.ruff_cache`) | `--version`, `--help`, lint without fix, `format --check`, type check, unit tests that need no database or network, or only an isolated one | May run, with approval |
| `writes` | Changes tracked files or build output | formatters, `lint --fix` / `--write`, `build`, code generators, `go mod tidy` | Never |
| `db` | Reads or writes a database that isn't isolated and throwaway | migrations, seeds, setup scripts, tests on a dev or shared DB, DB resets | Never (see §Disposable database) |
| `network` | Downloads or calls an external service | installs, `docker pull`, tests that record or hit live APIs | Never |
| `deploy` | Releases, publishes or deploys | release and deploy scripts, `npm publish`, tag pushes, `docker push` | Never |
| `destructive` | Deletes data or state | `docker compose down -v`, `rm -rf`, `git clean`, cache or volume wipes | Never |

A command in more than one class takes the most restrictive one. "Starts a server" counts as
`writes` unless it is only a `--help` check.

## Project file outline

Use only the sections the repo has facts for. Typical order and budget:

1. `# <Project name>`: one or two lines on what it is and the stack.
2. `## Commands`: one line each, exact text, run from where (`cd backend && …`). Mark commands that
   write, and give the check-only form where one exists.
3. `## Structure`: only the non-obvious parts (where tests, migrations and generated code live).
4. `## Conventions`: only what differs from the language and framework defaults.
5. `## Git`: message style, branch naming, PR rules, if the repo has them.
6. `## Pitfalls`: database the tests use, generated files and their generators, deploy and release
   triggers, required env vars, slow or flaky tests, commands with surprising side effects.

## Writing rules

- Exact commands only, copied from the source you cited. Never write a plausible command the repo
  doesn't contain.
- `(unverified)` after any line you couldn't confirm; `(unverified: <reason>)` when Phase 3 couldn't
  run it.
- Every line must be something Claude would get wrong without it. Drop general advice.
- Don't restate or contradict the global rules below. Write the repo's facts that those rules need
  (which DB, which trigger, which files are generated), not the rules themselves.
- No facts from other projects, no examples from other stacks.
- If another AI file (`AGENTS.md`, `.cursor/rules`) already holds the same facts, don't copy them.
  Propose importing it (`@AGENTS.md`) or name the duplication in the report.

## Where things belong

- **Project file:** facts about this repo (commands, paths, triggers, DB, conventions).
- **Global rules file** (`~/.claude/rules/foundry.md`), already covering: explore first; plan and wait
  for approval; ask before deleting, dependency, config/CI, migration or credential changes; stay in
  scope; verify with check-only tests, lint and type checks; check the database before running
  anything that touches one; find deploy triggers before pushing or tagging; know what a command
  writes; never hand-edit generated files; approval for PRs, issues and comments; no secrets; tests
  for behavior changes. A finding that is stack-independent and could apply to any repo belongs here.
- **Skill:** a multi-step workflow that only matters for some tasks (a release checklist, a schema
  migration procedure, a stack's coding rules). Suggest it in the report; don't write it.

## Disposable database

Offer this only when a needed test suite writes to a non-isolated database. Ask first, naming the
exact commands and what they download. With an explicit yes:

1. Start a throwaway local instance with no volume and a unique name, bound to `127.0.0.1` on a free
   port (for example a container started with `--rm`).
2. Point only that one test command at it (an environment variable set for that command). Never
   edit the repo's env or settings files.
3. Remove the instance afterwards and confirm it's gone.

Never connect to a database named in the repo's settings, CI secrets, or any remote host.

## Report

```
## Project file
<path> — <created | merged>, <N> lines
## Commands
- Verified: <command> — <what showed it works>
- Fixed: <old> → <new> — <why>
- Failed: <command> — <error, one line>
- Not run: <command> — <class or reason>
## Uncertainties
- <item> — <what would settle it>
## Belongs elsewhere
- Skill: <workflow> — <why>
- Global rules: <rule> — <why>
- Other files: <suggested change> — not made (this skill only writes the project file)
```
