# Discovery: maybe-finance/maybe

| | |
|---|---|
| Source | https://github.com/maybe-finance/maybe |
| Commit | `77b5469832758d1cbee1a940f3012a1ae1c74cd3` (2025-07-24), shallow clone |
| Stack | Ruby on Rails (Hotwire, ViewComponent, Tailwind v4), Postgres, Redis + Sidekiq, importmap, Biome for JS, Docker |
| Method | Read-only. `.env*.example` read for key names only. `git status` clean afterwards. |

## Commands

| Purpose | Command | Mutates? |
|---|---|---|
| Setup | `bin/setup` | **Yes: `bundle install`, `db:prepare`, `log:clear tmp:clear`, `bin/rails restart`** |
| Dev | `bin/dev` (Procfile.dev: web, tailwind watch, sidekiq) | Starts services |
| Test | `bin/rails test`; one file `bin/rails test path:line`; `bin/rails test:system` | Writes the test DB (fixtures) |
| Test + DB reset | `bin/rails test:db` | **Resets the test DB** |
| Lint Ruby | `bin/rubocop` (CLAUDE.md pre-PR form: `bin/rubocop -f github -a`) | **`-a` auto-corrects** |
| Lint ERB | `bundle exec erb_lint ./app/**/*.erb -a` | **`-a` auto-corrects** |
| Lint JS | `npm run lint` (`biome lint`); `lint:fix`/`format` write | No / Yes |
| Security | `bin/brakeman --no-pager`, `bin/importmap audit` | No |
| DB | `bin/rails db:migrate` / `db:rollback` / `db:seed` | **Yes** |

## Structure
- `app/models` (business logic; avoid `app/services`), `app/controllers`, `app/components` (ViewComponent + co-located Stimulus), `app/javascript/controllers`, `app/views`
- `db/migrate`, `db/schema.rb` (generated); `test/` with `fixtures/`, `support/`, `vcr_cassettes/` (25)
- `vendor/javascript/` pinned via importmap; `config/database.yml`

## Conventions (from CLAUDE.md and `.cursor/rules`)
- `Current.user` / `Current.family`, never `current_user` / `current_family`.
- Minitest + fixtures only (no RSpec or factories); 2–3 fixtures per model; mocha for mocks; VCR for external HTTP.
- Skinny controllers, fat models; ViewComponent vs partial decision rules; declarative Stimulus actions.
- Tailwind functional tokens (`text-primary`, not `text-white`); `icon` helper, never `lucide_icon`.
- Don't add new design-system styles without permission. Hardcode English strings (ignore i18n).
- Minimize dependencies: a strong reason is required.
- Before a PR: tests, rubocop, erb_lint, brakeman must all pass.

## Safety risks
1. **Which DB do tests hit?** `config/database.yml` uses `ENV.fetch("POSTGRES_DB")` for **development,
   test and production alike**. If `POSTGRES_DB` is set in the shell (the self-hosting
   `compose.example.yml` sets it to `maybe_production`), tests load fixtures into that same database.
   Unset, they use `maybe_test`. The devcontainer doesn't pass it to the app container, so it's safe there.
2. **Migrations:** existing AI rules say "Do not automatically run migrations".
3. **Generated files:** `db/schema.rb` ("auto-generated … use the migrations feature"). `vendor/javascript/*`
   is pinned by `bin/importmap`, not hand-written.
4. **"Setup" and "lint" mutate:** `bin/setup` prepares the DB and restarts the app; the documented
   pre-PR lint commands use `-a` (auto-correct).
5. **Deploy/publish trigger:** push to `main` or a `v*` tag → `publish.yml` runs CI, then builds and pushes
   a Docker image to `ghcr.io`. `workflow_dispatch` can publish any ref.
6. **External services:** Plaid, Synth, OpenAI, Stripe. Tests force Plaid sandbox and replay VCR
   cassettes with `filter_sensitive_data`. Re-recording cassettes calls the real APIs.
7. **Existing prohibitions:** don't run `rails server`, `touch tmp/restart.txt` or `rails credentials`.

## Existing AI instructions
- `CLAUDE.md`: **272 lines** (S5 project cap is 150). It mixes commands, prohibitions, architecture prose
  and long code examples.
- `.cursor/rules/*.mdc`: 9 files, 738 lines. Six are `alwaysApply: true` (~490 lines always loaded).
  `general-rules.mdc` repeats CLAUDE.md's rules (`Current.user`, prohibitions) word for word.
- `self_improve.mdc` (applied to `**/*`) contains a **Prisma/TypeScript example in a Rails repo**:
  copied from another project, so the facts don't belong here.
- `cursor_rules.mdc` is a meta-rule about how to write rules.
