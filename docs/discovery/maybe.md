# Discovery: maybe-finance/maybe

| | |
|---|---|
| Source | https://github.com/maybe-finance/maybe |
| Commit | `77b5469832758d1cbee1a940f3012a1ae1c74cd3` (2025-07-24), shallow clone |
| Stack | Ruby on Rails (Hotwire, ViewComponent, Tailwind v4), Postgres, Redis + Sidekiq, importmap, Biome for JS, Docker |
| Method | Read-only: `git ls-files`, file reads, `grep`. Nothing installed, built or run. `git status` clean afterwards. |
| `.env` | The repo tracks only templates (`.env.example`, `.env.local.example`, `.env.test.example`); there's no real `.env`. Only those templates were read. |
| Re-verified | 2026-12-04, same commit. Every fact has an ID (`M.nn`) and its upstream source: a `file:line`, or the command used where there's no line to cite (a file's absence or git metadata). Facts marked *derived* are inferences. [layer-map.md](../layer-map.md) cites these IDs. |

Paths are relative to the repo root.

## Commands

| ID | Fact | Mutates? | Upstream |
|---|---|---|---|
| M.01 | Setup: `bin/setup` runs `bundle install`, `bin/rails db:prepare`, `log:clear tmp:clear`, then `bin/rails restart` | **Installs, prepares the DB, clears logs, restarts the app** | `bin/setup:18`, `:26`, `:29`, `:32`; `CLAUDE.md:33` |
| M.02 | Dev: `bin/dev` (Rails, Sidekiq, Tailwind watcher) | Starts services | `CLAUDE.md:8` |
| M.03 | Test: `bin/rails test`; one file or line `bin/rails test path:line`; system tests `bin/rails test:system` ("use sparingly") | Writes the test DB (fixtures) | `CLAUDE.md:13-17` |
| M.04 | `bin/rails test:db` "Run tests with database reset" | **Resets the test DB** | `CLAUDE.md:14` |
| M.05 | The documented pre-PR lint commands auto-correct: `bin/rubocop -f github -a`, `bundle exec erb_lint ./app/**/*.erb -a` | **`-a` rewrites files** | `CLAUDE.md:44-45` |
| M.06 | Check-only forms: `bin/rubocop` (no `-a`); `bundle exec erb_lint ./app/**/*.erb` (no `-a`, *derived from M.05*); `npm run lint` = `biome lint`; `npm run format:check`. `lint:fix` and `format` write | No | `CLAUDE.md:20-21`; `package.json:11-14` |
| M.07 | Security: `bin/brakeman --no-pager`; `bin/importmap audit` (CI) | No | `CLAUDE.md:48`; `.github/workflows/ci.yml:37` |
| M.08 | DB: `bin/rails db:migrate`, `db:rollback`, `db:seed` | **Yes** | `CLAUDE.md:28-30` |

## Structure (context, not rules)
- `app/models` (business logic), `app/controllers`, `app/components` (ViewComponent + co-located Stimulus), `app/javascript/controllers`, `app/views`
- `db/migrate`, `db/schema.rb` (generated); `test/` with `fixtures/`, `support/`, `vcr_cassettes/` (25)
- `vendor/javascript/` pinned via importmap; `config/database.yml`

## Conventions (from CLAUDE.md, `.cursor/rules` and CONTRIBUTING)

| ID | Fact | Upstream |
|---|---|---|
| M.09 | `Current.user` / `Current.family`, never `current_user` / `current_family` | `CLAUDE.md:55-56`; `.cursor/rules/general-rules.mdc:8-9` |
| M.10 | Minitest + fixtures only (never RSpec or factories); 2–3 fixtures per model | `.cursor/rules/testing.mdc:11-12`; `CLAUDE.md:239` |
| M.11 | `mocha` for mocks; VCR for external API tests | `CLAUDE.md:134`, `:271`; `.cursor/rules/testing.mdc:83` |
| M.12 | Testing policy: "Only write tests for critical and important code paths"; "Write tests as you go, when required" | `.cursor/rules/testing.mdc:17-18` |
| M.13 | Test boundaries: test the output of query methods; test that commands were called with the right params | `.cursor/rules/testing.mdc:52-53` |
| M.14 | Business logic in `app/models/`; avoid `app/services/` | `CLAUDE.md:162` |
| M.15 | Hotwire first; ViewComponent vs partial decision rules; Stimulus controller guidelines | `CLAUDE.md:166`, `:196-218` |
| M.16 | Tailwind functional tokens (`text-primary`, not `text-white`); `icon` helper, never `lucide_icon` | `CLAUDE.md:112`, `:114`, `:172`, `:187-188` |
| M.17 | Never create new design-system styles without permission | `CLAUDE.md:191`; `.cursor/rules/ui-ux-design-guidelines.mdc:21` |
| M.18 | Ignore i18n; hardcode English strings | `CLAUDE.md:60`; `.cursor/rules/general-rules.mdc:14` |
| M.19 | Minimize dependencies: "Strong technical/business reason required" | `CLAUDE.md:156-158` |
| M.20 | Before a PR: tests, rubocop, erb_lint, brakeman; "Only proceed with pull request creation if ALL checks pass". All GitHub checks must pass before review | `CLAUDE.md:35-50`; `CONTRIBUTING.md:40` |
| M.21 | Read the project conventions before writing code: "Prior to generating any code, carefully read the project conventions and guidelines"; "Before contributing, familiarize yourself with our project conventions" | `.cursor/rules/general-rules.mdc:10-13`; `CONTRIBUTING.md:7` |
| M.22 | Among competing PRs, maintainers take the one that "stays within the scope of work" | `CONTRIBUTING.md:11` |

## Safety risks

| ID | Fact | Upstream |
|---|---|---|
| M.23 | **Which DB do tests hit?** `database.yml` uses `ENV.fetch("POSTGRES_DB")` for **development, test and production alike**. If `POSTGRES_DB` is set in the shell (the self-hosting `compose.example.yml` sets it to `maybe_production`), tests load fixtures into that database. Unset, they use `maybe_test`. The devcontainer sets it only on the DB service, not the app container, so it's safe there | `config/database.yml:12`, `:16`, `:20`; `compose.example.yml:33`; `.devcontainer/docker-compose.yml:1-10`, `:29-30` |
| M.24 | "Do not automatically run migrations" | `.cursor/rules/general-rules.mdc:21`; `CLAUDE.md:64` |
| M.25 | **Generated:** `db/schema.rb` ("auto-generated … please use the migrations feature") | `db/schema.rb:1-2` |
| M.26 | **Pinned, not hand-written:** `vendor/javascript/*` is managed by `bin/importmap` | `config/importmap.rb:1` |
| M.27 | **Publish trigger:** push to `main` or a `v*` tag → `publish.yml` runs CI, then builds and pushes a Docker image to `ghcr.io` | `.github/workflows/publish.yml:3-14`, `:18`, `:26` |
| M.28 | `publish.yml` also has `workflow_dispatch` with a `ref` input, so it can build and publish **any** ref | `.github/workflows/publish.yml:4-7`, `:44` |
| M.29 | External services: tests force Plaid sandbox and replay VCR cassettes with `filter_sensitive_data` for Synth, OpenAI, Stripe and Plaid keys | `test/test_helper.rb:12-13`, `:27-37` |
| M.30 | Re-recording (or deleting) a cassette makes the test call the **real** external API with whatever keys are in the environment. *Derived from the VCR + webmock setup (VCR records a missing cassette by default); upstream doesn't state it, and it wasn't run.* | `test/test_helper.rb:27-37` |
| M.31 | Prohibitions: don't run `rails server`, `touch tmp/restart.txt` or `rails credentials` | `.cursor/rules/general-rules.mdc:18-20`; `CLAUDE.md:61-63` |

## Existing AI instructions

| ID | Fact | Upstream |
|---|---|---|
| M.32 | `CLAUDE.md`: **272 lines** (`wc -l`; 10,962 bytes upstream, 11,234 in a CRLF checkout). S5's project cap is 150. It mixes commands, prohibitions, architecture prose and long code examples | `CLAUDE.md:1-272` |
| M.33 | `.cursor/rules/*.mdc`: 9 files, 738 lines. Six are `alwaysApply: true` | line 4 of `cursor_rules`, `general-rules`, `project-conventions`, `project-design`, `self_improve`, `ui-ux-design-guidelines` (`.cursor/rules/*.mdc`); counts from `wc -l` |
| M.34 | `general-rules.mdc` repeats CLAUDE.md's rules (`Current.user`, prohibitions) word for word | `.cursor/rules/general-rules.mdc:8-21` vs `CLAUDE.md:55-64` |
| M.35 | `self_improve.mdc` (`globs: **/*`, `alwaysApply: true`) contains a **Prisma/TypeScript example in a Rails repo**, copied from another project | `.cursor/rules/self_improve.mdc:3-4`, `:37`, `:42` |
| M.36 | `cursor_rules.mdc` is a meta-rule about how to write rules | `.cursor/rules/cursor_rules.mdc:1-7` |
| M.37 | No AI-contribution restriction in CONTRIBUTING (it points contributors to the LLM-oriented conventions file) | `CONTRIBUTING.md:5-12` |
