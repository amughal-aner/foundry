# Discovery: pocketbase/pocketbase

| | |
|---|---|
| Source | https://github.com/pocketbase/pocketbase (README says the repo has moved off GitHub; this is the mirror) |
| Commit | `7f2773ec234b62d0b80ca47c508397cb3d0da3ea` (2026-10-26), shallow clone |
| Stack | Go 1.27 library + example binary, embedded SQLite, Svelte/Vite admin UI (Node 24+, npm, dprint), goreleaser |
| Method | Read-only. The Windows checkout needed `core.longpaths=true` (index fix-up only, no content change). `git status` clean afterwards. |

## Commands

| Purpose | Command | Mutates? |
|---|---|---|
| Run | `cd examples/base && go run main.go serve` | Creates `pb_data/` there; starts a server on :8090 |
| Test | `go test ./...` / `make test` | No: tests clone fixtures to a temp dir |
| Coverage | `make test-report` | Writes `coverage.out` |
| Lint | `golangci-lint run -c ./golangci.yml ./...` / `make lint` | No |
| UI dev | `cd ui && npm install && npm run dev` | Installs deps |
| UI build | `cd ui && npm run build` = `dprint fmt && vite build` | **Yes: reformats UI source and rewrites `ui/dist/`** |
| JS types | `make jstypes` | **Rewrites `plugins/jsvm/internal/types/generated/types.d.ts`** |
| Release | `goreleaser release --clean` (CI only) | `before` hook runs `go mod tidy` |

## Structure
- Root package `pocketbase.go`; `core/` (app, DB, records), `apis/` (HTTP), `forms/`, `mails/`, `tools/`, `plugins/{jsvm,migratecmd,ghupdate}`
- `migrations/`: Go migration files, timestamp-prefixed
- `tests/`: test helpers; `tests/data/` is a **committed SQLite fixture** (`data.db`, `auxiliary.db`, `storage/`)
- `ui/`: admin SPA source; `ui/dist/` (94 files) is **committed build output**, embedded via `ui/embed.go`
- `examples/base/`: the `main` used for prebuilt binaries

## Conventions
- Standard `testing` package; add unit or integration tests with each change.
- golangci v2 with a fixed linter set; `gofmt` + `goimports`.
- One branch per fix or feature, from `master`.
- After UI changes, run `npm run build` and commit `ui/dist`.

## Safety risks
1. **Test DB isolation is correct here (positive case).** `tests.NewTestApp` calls `TempDirClone`, which
   copies `tests/data` into `os.MkdirTemp("", "pb_test_*")`, and `Cleanup` removes it. Tests never
   write to the committed fixture. This is the pattern to look for. Editing or regenerating the fixture
   DBs changes every test's baseline.
2. **Generated or built files, do not hand-edit:** `ui/dist/**` (CI rebuilds it, and goreleaser fails as
   "dirty" if the committed copy is stale), `plugins/jsvm/internal/types/generated/types.d.ts`
   ("GENERATED CODE - DO NOT MODIFY BY HAND").
3. **"Build" mutates source.** `npm run build` runs `dprint fmt` first.
4. **Release trigger:** `release.yaml` runs on every push and PR as a snapshot. A push of a **`v*` tag**
   publishes a real GitHub release (multi-OS binaries). Tagging is the deploy.
5. **Running the server** writes `pb_data/` (SQLite, uploads) next to the binary.

## Existing AI instructions
- None (no `CLAUDE.md`, `AGENTS.md`, `.cursor/`, Copilot instructions).
- `CONTRIBUTING.md`: "Due to recent LLM spam, PRs are temporary disabled … LLM contributions are not welcome."
