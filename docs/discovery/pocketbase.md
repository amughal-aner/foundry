# Discovery: pocketbase/pocketbase

| | |
|---|---|
| Source | https://github.com/pocketbase/pocketbase (README says the repo has moved off GitHub; this is the mirror) |
| Commit | `7f2773ec234b62d0b80ca47c508397cb3d0da3ea` (2026-10-26), shallow clone |
| Stack | Go 1.27 library + example binary, embedded SQLite, Svelte/Vite admin UI (Node 24+, npm, dprint), goreleaser |
| Method | Read-only: `git ls-files`, file reads, `grep`. Nothing installed, built or run. `git status` clean afterwards. |
| Long paths | A Windows checkout needs long-path support. The re-check clone (2026-12-04) used `git -c core.longpaths=true clone …`, which applies to that one command only: `git config --local --get core.longpaths` returns nothing afterwards, so nothing was written to the clone's config. The first pass (2026-11-30) didn't record which form it used. |
| Re-verified | 2026-12-04, same commit. Every fact has an ID (`P.nn`) and its upstream source: a `file:line`, or the command used where there's no line to cite (a file's absence or git metadata). Facts marked *derived* are inferences. [layer-map.md](../layer-map.md) cites these IDs. |

Paths are relative to the repo root.

## Commands

| ID | Fact | Mutates? | Upstream |
|---|---|---|---|
| P.01 | Run: `cd examples/base && go run main.go serve` starts a server on `:8090` and creates `./pb_data/` (SQLite, uploads) next to the binary | **Writes `pb_data/`; starts a server** | `CONTRIBUTING.md:37-40`; `pocketbase.go:53`, `:90-92` |
| P.02 | Test: `go test ./...` or `make test` (`go test ./... -v --cover`) | No (see P.14) | `Makefile:4-5`; `CONTRIBUTING.md:44-52` |
| P.03 | Coverage: `make test-report` writes `coverage.out`, then opens an HTML report (`go tool cover -html`) | **Writes `coverage.out`** | `Makefile:10-12` |
| P.04 | Lint: `golangci-lint run -c ./golangci.yml ./...` or `make lint` | No | `Makefile:1-2`; `CONTRIBUTING.md:54-61` |
| P.05 | UI dev: `cd ui && npm install && npm run dev` | Installs deps | `CONTRIBUTING.md:69-73` |
| P.06 | UI build: `npm run build` = `dprint fmt && vite build` | **Reformats UI source and rewrites `ui/dist/`** | `ui/package.json:7` |
| P.07 | JS types: `make jstypes` | **Rewrites `plugins/jsvm/internal/types/generated/types.d.ts`** | `Makefile:7-8` |
| P.08 | Release: goreleaser's `before` hook runs `go mod tidy` | **Can rewrite `go.mod` / `go.sum`** | `.goreleaser.yaml:7-9` |

## Structure (context, not rules)
- Root package `pocketbase.go`; `core/` (app, DB, records), `apis/` (HTTP), `forms/`, `mails/`, `tools/`, `plugins/{jsvm,migratecmd,ghupdate}`
- `migrations/`: Go migration files, timestamp-prefixed
- `tests/`: test helpers; `tests/data/` is a **committed SQLite fixture** (`data.db`, `auxiliary.db`, `storage/`)
- `ui/`: admin SPA source; `ui/dist/` (94 files) is **committed build output**, embedded via `ui/embed.go`
- `examples/base/`: the `main` used for prebuilt binaries

## Conventions

| ID | Fact | Upstream |
|---|---|---|
| P.09 | Tests use the standard `testing` package. Adding unit/integration tests is listed under "**it is a good idea to**" before a PR: a suggestion, not a requirement | `CONTRIBUTING.md:42-44` |
| P.10 | Running the linter is in the same "good idea to" list | `CONTRIBUTING.md:42`, `:54-61` |
| P.11 | The linter set is fixed in `golangci.yml` and includes `gofmt` and `goimports` | `golangci.yml:29-31` |
| P.12 | "It is recommended to create a new branch from master for each of your bugfixes and features", which is required when submitting several PRs, "to keep the changes separate for review" | `CONTRIBUTING.md:25-27` |
| P.13 | After UI changes, build the UI so it can be embedded in the Go package (and commit `ui/dist`, see P.15) | `CONTRIBUTING.md:85`; `ui/embed.go:11` |
| P.20 | Schema migrations are timestamp-prefixed Go files in `migrations/`, registered from `init()` | `migrations/1640988000_aux_init.go:1`, `:7` |

## Safety risks

| ID | Fact | Upstream |
|---|---|---|
| P.14 | **Test DB isolation is correct here (the positive case).** `tests.NewTestApp` calls `TempDirClone`, which copies `tests/data` into `os.MkdirTemp("", "pb_test_*")`, and cleanup removes it. Tests never write to the committed fixture. Editing or regenerating the fixture DBs changes every test's baseline | `tests/app.go:48`, `:101`, `:839-840` |
| P.15 | **Committed build output, do not hand-edit:** `ui/dist/**`. CI rebuilds the UI before goreleaser, and a stale committed copy fails the release as "dirty" | `.github/workflows/release.yaml:35-37`; `ui/embed.go:11` |
| P.16 | **Generated file:** `types.d.ts` ("GENERATED CODE - DO NOT MODIFY BY HAND") | `plugins/jsvm/internal/types/generated/types.d.ts:2` |
| P.17 | **Release trigger:** `release.yaml` runs on every push and PR as a snapshot. A push of a **`v*` tag** drops `--snapshot` and publishes a real GitHub release (multi-OS binaries). Tagging is the deploy | `.github/workflows/release.yaml:3-5`, `:15-16`, `:49-54` |

## Existing AI instructions

| ID | Fact | Upstream |
|---|---|---|
| P.18 | None: no `CLAUDE.md`, `AGENTS.md`, `.cursor/` or Copilot instructions | no line (absence): `git ls-files` |
| P.19 | "Due to recent LLM spam, PRs are temporary disabled and only existing collaborators can open a PR." Others are asked to consider "opening an issue or discussion" instead; "LLM contributions are not welcome". This is a contribution-access policy, **not** a plan-first rule | `CONTRIBUTING.md:3-6` |
