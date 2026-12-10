# Decisions log

Source of truth for config formats is the official docs at `https://code.claude.com/docs/en/<page>.md`,
fetched raw on **2026-11-09** against **Claude Code 2.1.319**. `plan.md` is the build plan (moved to
`docs/build-plan.md` in Phase 4). Where the docs and `plan.md` disagree,
the docs win and the difference is listed under **Conflicts with plan.md**.

---

## Preflight (Phase 0)

| Check | Result |
|---|---|
| `claude --version` | 2.1.319 (≥ 2.1.286 required) ✔ |
| `git` | 2.54.0.windows.1 ✔ (≥ 2.31, needed by `claude plugin eval`) |
| `python3` | ✘ on this machine it is the Microsoft Store stub (`WindowsApps\python3.exe`), which doesn't run Python |
| `python` / `py -3` | Python 3.12.10 ✔ |
| `uv` | ✘ **not installed**, so `uv sync` is blocked until the user installs it |
| `claude plugin eval --help` | available ✔ (GA since v2.1.269; a server-side gate would only show on a real run) |
| `claude plugin details --help` | available ✔ |
| Name clashes in `~/.claude` | none (no `foundry` skills, agents or marketplaces) |
| Team OSes | **Windows + macOS** (user answer, 2026-11-09) |

---

## D-001: How hook commands invoke Python (Windows + macOS)

**Problem.** No single interpreter name works on both OSes. macOS has `python3` and usually no
`python`, while Windows has `python` / `py` and a `python3` that is often the Store stub. Exec-form
hooks (`command` + `args`) need one real executable name, so they can't solve this.

**Decision.** Hooks use **shell form** and call a tiny POSIX launcher, `py`, via `sh`:

```json
{ "type": "command",
  "command": "sh \"${CLAUDE_PLUGIN_ROOT}/hooks/scripts/py\" \"${CLAUDE_PLUGIN_ROOT}/hooks/scripts/guard_bash.py\"",
  "timeout": 10, "onFailure": "continue" }
```

- The launcher uses only `command -v` lookups, with no extra process spawn. On Windows
  (`uname` = MINGW/MSYS/CYGWIN) it tries `python`, `py`, `python3`, in that order; elsewhere
  `python3`, `python`. It then `exec`s the first one found. If none is found, it prints a
  `foundry:` warning to stderr and exits 0.
- The Python scripts check `sys.version_info >= (3, 10)` themselves and exit 0 if it's too old.
- We invoke it as `sh <path>`, so it needs no executable bit (git on Windows often drops it).
- Shell form on Windows runs in **Git Bash**. Teammates on Windows must have Git for Windows
  installed; README will say so. Without Git Bash, shell-form hooks run in PowerShell, `sh`
  isn't found, and `onFailure: "continue"` keeps the session usable (guards degrade to no-ops).
- `${CLAUDE_PLUGIN_ROOT}` is double-quoted per the docs (shell form). On Windows it's substituted
  with forward slashes.
- The project-side `ruff_on_edit.py` hook uses the same launcher. Bootstrap copies it to
  `.claude/hooks/py`, and the hook calls it via `"$CLAUDE_PROJECT_DIR"/.claude/hooks/py`.

---

## Verified schemas

### Plugin manifest: `plugins/foundry/.claude-plugin/plugin.json` (plugins/manifest-reference)
- Only `name` is required (kebab-case, and no `claude-`/`anthropic-` prefix). Validate **warns** when
  `version`, `description` or `author` is missing, so we set all of them.
- `author` = `{ "name": required, "email"?, "url"? }`. Also optional: `$schema`, `displayName`,
  `homepage` (must parse as a URL), `repository`, `license`, `keywords`.
- Unknown top-level keys are stripped (validate warns, `--strict` fails).
- **Only** `plugin.json` goes in `.claude-plugin/`. Components sit at the plugin root.
- Default component dirs: `skills/<name>/SKILL.md`, `agents/*.md` (recursive), `hooks/hooks.json`,
  `.mcp.json`. With no manifest keys for them, these are auto-discovered, so our manifest declares none.
- `--plugin-dir` must point at the plugin root (`plugins/foundry`), **not** the marketplace root.

```json
{ "name": "foundry", "version": "0.1.0",
  "description": "...", "author": { "name": "..." } }
```

### Plugin default settings (plugins/components → "Default settings")
- A plugin-root `settings.json` (or manifest `settings`) honors **only `agent` and
  `subagentStatusLine`**. Every other key, `permissions` included, **is dropped**.
  > **Unverified as of 2026-12-07 (AL-908 review):** the current plugins reference no longer lists
  > which keys a plugin `settings.json` honors. Re-check the docs before relying on this.
  > The conclusion below (deny rules go into each project via bootstrap) is unaffected either way.
- ⇒ Plugin default settings **cannot** carry `permissions.deny`. Deny rules must be written into
  each project's `.claude/settings.json` by bootstrap (as plan.md already intends).

### Path variables (plugins/components, skills)
- `${CLAUDE_PLUGIN_ROOT}`: install dir (versioned cache; don't write there). `${CLAUDE_PLUGIN_DATA}`:
  persistent dir. `${CLAUDE_PROJECT_DIR}`: project root.
- These are substituted in skill/agent content, in hook commands, and in **Bash rules inside a skill's
  `allowed-tools`**, and exported as env vars to hook processes.
- `${CLAUDE_SKILL_DIR}` = the skill's own directory (skills only).

### Marketplace: `.claude-plugin/marketplace.json` (plugins/marketplace-reference)
- Required: `name` (letters/digits/`.`/`_`/`-`, not reserved; `foundry` is fine), `owner`
  (`{name, email?, url?}`), `plugins[]`. Validate warns when top-level `description` is missing.
- Entry: `name` + `source` required. A relative `source` must start with `./` and resolves from the
  marketplace root (the dir containing `.claude-plugin/`). It can't contain `..`, and backslashes are refused.
- Don't set `version` on both the entry and `plugin.json` (validate warns; `plugin.json` wins).

```json
{ "name": "foundry", "owner": { "name": "<team>" }, "description": "...",
  "plugins": [ { "name": "foundry", "source": "./plugins/foundry", "description": "..." } ] }
```

### Skills: `SKILL.md` frontmatter (skills → Frontmatter reference)
- Must open with `---` on line 1. All fields are optional. Unknown fields are ignored silently.
- Fields we use: `name`, `description`, `argument-hint`, `disable-model-invocation`,
  `allowed-tools` (space/comma string or YAML list), `when_to_use` (avoid it: it counts toward the
  listing), `context: fork` + `agent`, `paths`.
- The description listing cap is 1,536 chars (description + when_to_use); our own cap is 200.
  Avoid `<`/`>` in descriptions (shown as `&lt;`).
- `disable-model-invocation: true` ⇒ the description is **not** in context (zero always-on cost) and
  the skill can't be preloaded into subagents.
- `allowed-tools` pre-approves listed tools **for the invoking turn only**. It doesn't restrict tools.
  Example: `allowed-tools: Bash(${CLAUDE_SKILL_DIR}/scripts/render.sh *)`.
- Substitutions: `$ARGUMENTS`, `$ARGUMENTS[N]`, `$N`, `$name` (via `arguments`),
  `${CLAUDE_SESSION_ID}`, `${CLAUDE_EFFORT}`, `${CLAUDE_SKILL_DIR}`, `${CLAUDE_PROJECT_DIR}`,
  `${CLAUDE_PLUGIN_ROOT}`, `${CLAUDE_PLUGIN_DATA}`. Dynamic context: `` !`cmd` ``.
- Plugin skill command = `/<plugin>:<dir or name>`.
- **Run-verify-before-commit** (v2.1.286+): applies when a model-invocable skill named `verify`
  or `simplify` loads from the personal, project or additional-dir location. Plugin skills, bundled
  skills and synced skills **don't count**, and `disable-model-invocation: true` disables it. This
  confirms plan principle 6.

### Subagents: `agents/*.md` frontmatter (sub-agents, plugins/components)
- Required: `name` (no `:`; ≤ 256 chars) and `description`. camelCase field names.
- Fields: `tools` (comma string or list), `disallowedTools`, `model` (`sonnet|opus|haiku|fable|inherit|<id>`),
  `effort`, `maxTurns`, `skills`, `memory`, `background`, `omitClaudeMd`, `isolation: worktree`,
  `color`, `autoCompactWindow`, `experimental.cacheTtl`.
- **Plugin agents ignore `permissionMode`, `hooks`, `mcpServers` and `initialPrompt`.**
- Scoped name is `foundry:<name>`. A subagent sees no parent conversation, but **does** load the
  CLAUDE.md hierarchy and a git status snapshot (unless `omitClaudeMd: true`).
- `AskUserQuestion` is never available to subagents.

### Hooks: `plugins/foundry/hooks/hooks.json` (hooks, plugins/components)
- Shape: same as the settings `hooks` object, under a top-level `"hooks"` key. An optional top-level
  `"description"` is allowed.

```json
{ "description": "...",
  "hooks": { "<Event>": [ { "matcher": "Edit|Write",
      "hooks": [ { "type": "command", "command": "...", "timeout": 10, "onFailure": "continue" } ] } ] } }
```

- Matcher: letters/digits/`_`/`-`/space/`,`/`|` ⇒ an exact list (`Edit|Write`). Any other char ⇒
  an unanchored JS regex.
- Command handler fields: `command`, `args` (exec form, no shell), `shell` (`bash|powershell`),
  `timeout` (**seconds**, default 600), `async`, `asyncRewake`, `onFailure` (`continue|block`,
  v2.1.295+), `if` (one permission rule, tool events only), `statusMessage`.
- Shell form runs `sh -c` on macOS/Linux and **Git Bash on Windows (PowerShell if Git Bash is missing)**.
- Exit codes: `0` = success (stdout JSON applies). `2` = blocking error, with **stderr** as the reason.
  Other = non-blocking error (the action proceeds). Exception: on **Windows without Git Bash**, a
  failed shell-form PreToolUse hook **blocks**, unless `onFailure` is set.
- Exit 2 per event: `PreToolUse` blocks the call. `PostToolUse` can't block; stderr is shown to
  Claude. `Notification` ignores exit code and stderr.
- PreToolUse input: `tool_name`, `tool_input`, `tool_use_id`. File tools' `tool_input.file_path` is
  **always absolute**, with **backslashes on Windows** (normalize with `.replace("\\", "/")` and
  match segments, not `^`). NotebookEdit uses `tool_input.notebook_path`. Bash and PowerShell use
  `tool_input.command`.
- **PostToolUse feedback to Claude** (for `ruff_on_edit.py`): exit 0 and print exactly one JSON object:
  `{"hookSpecificOutput":{"hookEventName":"PostToolUse","additionalContext":"<summary>"}}`.
  It's injected as a system reminder next to the tool result. Cap is 10,000 chars. Nothing is blocked.
- Notification input: `message`, `title?`, `notification_type`. No decision control. Desktop
  notifications should use the JSON `terminalSequence` field (OSC 9: Windows Terminal/iTerm2/WezTerm,
  OSC 777: Ghostty/Warp/urxvt), because hooks have no `/dev/tty`.
- Plugin hooks fire whenever the plugin is enabled, including inside subagents.

### Permission rules (permissions)
- `Bash(cmd *)` matches subcommands across `&&`, `;`, `|` and `$()`. It doesn't stop `/bin/rm` or
  `sh -c '...'`, so it's best effort; the sandbox is the boundary.
- `PowerShell(...)` rules have the same shape, and aliases are canonicalized (`rm` → `Remove-Item`).
- `Read(path)` deny also blocks Edit/Write on that path, and covers `cat/head/tail/sed` in Bash. It
  does **not** cover NotebookEdit (add `Edit(...)`).
- Gitignore-style paths: `./x` = cwd-relative, a bare name matches at any depth, `!pattern` negates
  earlier `path`/`./path` rules in the same file. So `Read(!./.env.example)` can re-allow the example file.

### Path-scoped rules: `.claude/rules/*.md` (memory)
- `paths` is the only frontmatter field read (YAML list or comma string). The rule loads when
  Claude reads or writes a matching file.
- Block-level HTML comments in CLAUDE.md are stripped before injection, so they're free maintainer notes.

### Project settings for teammates (plugins/org → "Require plugins per repository")

```json
{ "extraKnownMarketplaces": {
    "foundry": { "source": { "source": "github", "repo": "<org>/<repo>" } } },
  "enabledPlugins": { "foundry@foundry": true } }
```

- The key must equal the marketplace `name`. `extraKnownMarketplaces` applies only after the folder
  is trusted. A relative-path plugin (ours) then installs from the marketplace copy.
- A non-GitHub host uses `{ "source": "git", "url": "...", "ref": "main" }`.

### Plugin evals: `claude plugin eval` (plugin-evals)
- Suite dir: `<plugin root>/evals/`, or `experimental.evals` / `--eval-dir`, which must be a
  **relative path under the plugin root with no `..`**.
- One case per directory: `prompt.md` (frontmatter `max_turns`, `timeout_seconds`, `allowed_tools`,
  `runs`, `model`, `tags`, `env`) + `graders/<name>.md`. Optional `case.yaml`
  (`schema_version: "1.1"`, `name`, `context.scaffold_script|add_dirs|history_file`).
- Graders: `regex` (`pattern`, `flags`, `match`, `target`: `last_message|trace|files|{source: file, path}`),
  `tool_used`, `tool_order`, `file_exists` (`path` glob), `llm`, `baseline`. No custom-code graders.
- Every run starts in an **empty** workspace. The fixture must be seeded by a bash `scaffold_script`,
  which runs only with `--scaffold`. Project `.claude/` and `CLAUDE.md` are never loaded in a run.
- The baseline arm (no plugin) runs by default. `tool_used: Skill` graders are excluded from Δ.
- Granting `Bash`/`PowerShell` needs an OS sandbox. **Native Windows has none**, so shell-granting
  cases must run on macOS or WSL2.
- Cost: cases × runs × 2 arms (+ judge calls). `--max-cost-usd` sets a hard ceiling.

### Validation and cost tools (plugins/cli-reference, plugins/measure)
- `claude plugin validate <dir> [--strict] [--json]`: exit 0 = pass (warnings allowed), 1 = fail.
  On a dir with both manifests (v2.1.289+), it validates the marketplace **and** the plugin, but a
  marketplace run doesn't open plugin component files in other dirs, so validate both paths.
- `claude --plugin-dir plugins/foundry plugin details foundry` prints the **always-on token estimate**
  (names + descriptions of skills/agents). This is a free cross-check for the Phase 3 `claude -p` measurement.

---

## Conflicts with plan.md (docs win)

| # | plan.md says | Docs say | Resolution |
|---|---|---|---|
| C-1 | `guard_bash.py` matcher `Bash`; deny rules `Bash(...)` only | On Windows the **PowerShell tool is primary**, and without Git Bash the Bash tool doesn't exist. A `Bash`-only hook never fires there | Matcher `Bash\|PowerShell`. The guard also checks PowerShell forms (`Remove-Item -Recurse -Force` on roots, `Get-Content`/`gc`/`type` on `.env`). The settings fragment adds the matching `PowerShell(...)` deny rules |
| C-2 | Plugin agents ignore `hooks`, `mcpServers`, `permissionMode` | They also ignore **`initialPrompt`** | Don't use it either |
| C-3 | Eval suite in repo-root `evals/cases/` | The `claude plugin eval` suite must sit **under the plugin root** (no `..`) | Suite goes in `plugins/foundry/evals/`. The answer key stays at repo-root `evals/answer-keys/`, and its regexes are inlined into graders (graders are hidden from the agent). The fallback runner stays at `evals/run_evals.py` if needed |
| C-4 | Eval runs copy the fixture into a temp dir | Runs start empty; seeding needs a bash `scaffold_script` + `--scaffold`. Bash-granting cases can't run on native Windows | Each case gets a `scaffold.sh` that copies `fixtures/sample-py-app`. Cases that need Bash (`review-diff`) run on macOS or WSL2; flagged at Gate 3 |
| C-5 | Windows hooks invoke Python via `py -3` or `python3` | Neither works on both OSes; exec form needs a single real `.exe` | D-001 shell-form launcher |
| C-6 | Guards "exit 0 on internal error" | On Windows without Git Bash, a failing PreToolUse hook **blocks** unless `onFailure` is set | Set `"onFailure": "continue"` on every foundry hook |
| C-7 | Marketplace example has no top-level `description` | Validate warns when it's missing | Add one |

## Deviations from plan.md (not doc conflicts; **approved by user 2026-11-09**)

| # | Decision | Why |
|---|---|---|
| P-1 | `notify.py` on Windows: emit a `terminalSequence` OSC 9 notification instead of a PowerShell MessageBox. macOS: `osascript display notification` + OSC 9. Linux: `notify-send` if on PATH | A MessageBox is modal: it would block the hook until clicked or killed at the 10 s timeout. The docs recommend `terminalSequence` for desktop notifications |
| P-2 | Settings fragment adds `Read(!./.env.example)` and `Read(!./.env.sample)` after `Read(./.env.*)` | Otherwise the deny blocks reading the safe example files, which contradicts `protect_paths` |
| P-3 | Bootstrap warns that a project `verify` skill **replaces the bundled `/verify`** (app launch + drive) in that repo | The docs confirm the replacement. That's the plan's intent (pre-commit checks), but it changes what `/verify` means for teammates |

## Phase 1 decisions

| # | Decision | Why |
|---|---|---|
| D-002 | Bootstrap writes files through a third script, `skills/bootstrap/scripts/apply_bootstrap.py` (`--dry-run`, `--approve PATH`). The interview answers go to `<project>/.claude/foundry.json`, which the script reads | Principles 7 and 11: deterministic, idempotent writes with diffs, which are testable. Hand-writing files with Claude can't guarantee "a second run changes nothing". Re-runs reuse the answers file |
| D-003 | Plugin scripts (hooks + bootstrap) support **Python ≥ 3.9**. The suite runs under uv-managed 3.9 and 3.12 | macOS Command Line Tools ship `python3` 3.9. A 3.10 floor would silently turn the guards off for Mac teammates. Running on 3.9 caught `Path.write_text(newline=)`, which is 3.10+ only |
| D-004 | `guard_bash` doesn't exempt quoted text: `echo "rm -rf /"` is **blocked** | A false positive costs one retry. Exempting quotes would let `bash -c 'rm -rf /'` through. Documented in the script header and tested |
| D-005 | `ruff_on_edit.py` runs `ruff check --fix`, **then** `ruff format`, then re-checks only if issues remain (plan said format, then check) | Ruff's recommended order: fixes such as removing an unused import leave blank gaps that only the formatter cleans. The re-check gives line numbers that match the formatted file |
| D-006 | `pack.json` gains `format_check` (`uv run ruff format --check .`), which `/verify` uses. Verify's `allowed-tools` is derived from the confirmed commands (Bash + PowerShell forms) | `/verify` must not modify files. The plan's `format` command rewrites them |
| D-007 | `templates/settings.base.json` (guard denies + git read rules) is always merged. The pack fragment adds runner permissions and the hook. Every Bash rule has a `PowerShell(...)` twin | The plan's "guard settings only" case when no pack matches. C-1 |
| D-008 | The Notification hook matches `permission_prompt\|idle_prompt\|elicitation_dialog\|elicitation_url_dialog` only | Avoids alerts for `auth_success`, `agent_completed` and the like |
| D-009 | The fixture uses a hatchling build backend (installed editable by `uv sync`), has its own `.gitignore`, and commits `uv.lock` | A realistic uv project. `uv.lock` makes `detect_stack` pick uv, and bootstrap appends to the existing `.gitignore` |

## Phase 2 decisions

| # | Decision | Why |
|---|---|---|
| D-010 | Skills call specialists with an explicit `subagent_type: "foundry:<agent>"` and say "not a fork". Steps after delegation are standing instructions ("when the report arrives, continue with step N") | Docs (sub-agents → background, fork mode): fork mode is **on by default** (v2.1.302+), so spawned subagents run in the background and Claude can't block on them in interactive sessions. Claude may also choose a fork on its own |
| D-011 | All four specialists use the §2.2 format verbatim. The architect writes its ≥ 2 options as `[Suggestion] Option X` findings. The security auditor's STRIDE mode tags titles `(S)…(E)` and lists empty categories under Not checked. The designer writes acceptance criteria as `AC:` findings. Skills build their docs (ADR, STRIDE table, brief) from those | Keeps one shared format (plan §2.2) while still giving each skill what it needs |
| D-012 | `code-reviewer` and `test-runner` get `PowerShell` alongside `Bash` | C-1: on Windows, shell commands often go through the PowerShell tool |
| D-013 | Skills that write a document pre-approve only that directory (`allowed-tools: Edit(docs/adr/**)` etc.). Per the docs, `Edit` rules cover the Write tool | Fewer prompts with no broad grants. `Write(path)` rules don't match paths |
| D-014 | `/foundry:audit` asks before reading anything (AskUserQuestion: Proceed / Narrow / Cancel) | Principle 12: warn about token cost first |

Always-on estimate after Phase 2 (`claude plugin details`): **~869 tokens** for 8 skills + 5 agents.

## Phase 3 decisions

| # | Decision | Why |
|---|---|---|
| D-015 | Measured always-on overhead with `evals/measure_overhead.py`: **743 tokens** (median of 3 per arm, identical every run). PASS against the 2,000 budget | Lower than the `plugin details` estimate (~869), which confirms the docs: `disable-model-invocation` skills cost nothing until typed. This resolves the Phase 1 observation |
| D-016 | `claude plugin eval` is available, so the fallback `run_evals.py` isn't built. The suite is generated into `plugins/foundry/evals/` by `evals/build_suite.py`, with patterns parsed from the answer key | C-3. One source of truth for hit patterns. `test_build_suite.py` fails if the suite drifts from the generator |
| D-017 | Case prompts are plain language (no slash command), identical in both arms, and name the exact output path | Plugin eval sends one prompt to both arms. Naming the path gives the baseline a fair chance and lets graders read the file. It also tests that the skill triggers on natural phrasing |
| D-018 | Hit patterns must not match the fixture's own source (enforced by a test). Pattern 4 lost `page \* page_size`, which is the buggy line itself | Otherwise a document that merely quotes the code scores a hit |
| D-019 | `review-diff` cases are tagged `needs-bash`: they need `--allow-tools "Bash(git *)"` and an OS sandbox, so they run on macOS/Linux/WSL2 only | Docs: Bash grants have no sandbox backend on native Windows, so runs are refused |
| D-020 | The §3.3 token criterion ("≤ 1.5× baseline tokens") is graded on **list-price cost per arm** from the eval report | `claude plugin eval` deletes run traces, so per-run token counts aren't kept. Both arms use the same model, so cost is proportional to tokens |
| D-021 | **User decision (2026-11-10):** stop the eval run after threat-model. system-design and product-brief are flagged "not evaluated" at Gate 3, and review-diff stays flagged under D-019 | Every eval run is a full `claude -p` child on the user's subscription credential, so the suite drains the same usage limit as interactive work (≈ 6 sessions per case). Killing the parent shell on Windows leaves the eval process tree running: stop it with `taskkill /T` |

Observation for Phase 3: `claude plugin details` reports ~84 always-on tokens for `bootstrap`, although
the skills docs say a `disable-model-invocation` description isn't in context. The Phase 3 `claude -p`
measurement decides which is right.

## Phase 4 decisions

| # | Decision | Why |
|---|---|---|
| D-022 | **User decision (2026-11-10):** marketplace repo is `amughal-aner/foundry` (GitHub); owner/author `Arshad Mughal`. `foundry.config.json` → `marketplace_source: {"source": "github", "repo": "amughal-aner/foundry"}`; `plugin.json` gains `repository`. The user commits, pushes and tags themselves. `test_marketplace_source_matches_readme` keeps the config and README in step | Bootstrap now writes `extraKnownMarketplaces` + `enabledPlugins` into each project (checked on a fixture copy: correct shape, second run unchanged). Pushing is outward-facing, so it stays with the user |
| D-023 | CI installs Claude Code with `npm install -g @anthropic-ai/claude-code@<pinned>` (Node 22), not the `curl \| bash` installer, and sets `DISABLE_AUTOUPDATER=1` | Docs (setup): the npm package ships the same native binary and takes an exact version. Reproducible, and no pipe-to-shell. `claude plugin validate` needs no login (checked locally with an empty `CLAUDE_CONFIG_DIR`) |
| D-024 | CI tests run on ubuntu/macos/windows with Python 3.12, plus ubuntu with 3.9 (`uv run --isolated --no-project --python 3.9 --with pytest pytest`). Shell is bash on every OS | The team uses Windows + macOS. 3.9 is the plugin-script floor (D-003). Windows runners provide Git Bash, the same shell the hooks use (D-001) |
| D-025 | No `LICENSE` and no icon. `claude plugin validate` reports README/LICENSE/icon under "plugin directory checks", which don't affect the verdict | Those checks are for submitting to Anthropic's public plugin directory. foundry is a private team marketplace. The root `README.md` now satisfies the README check |
| D-026 | Release tag is `v0.1.0`, as the plan says, not the `foundry--v0.1.0` that `claude plugin tag` would create | One plugin per marketplace, so a plain repo-level tag is clear. Switch to `claude plugin tag` if a second plugin is added |

## S5 decisions (AL-908, framework layer map)

**Status: accepted.** Confirmed by the tech lead (Arshad Mughal) on 2026-12-07. Full reasoning and
evidence are in [layer-map.md](layer-map.md) ("Classification decisions"); the review is recorded in
that file's sign-off table.

| # | Decision | Why |
|---|---|---|
| D-027 | Schema migrations (K11) are a **Skill** (`db-migration`, S6T3), not Global | The workflow appears in F, P and M but only matters for schema work. The dangerous part, running migrations without approval, is already Global (G3). Keeps the global file small |
| D-028 | Stack packs (K13, K14, K16) belong to the **Skill** layer | They are path-scoped and load on demand, like skills. Keeps S5 at three layers |
| D-029 | Deliver the global layer as **`~/.claude/rules/foundry.md`**, written by a setup command (S5T2/S5T4). Fallback: a SessionStart hook. Rejected: merging into the user's `~/.claude/CLAUDE.md`, and a forced output style | Docs (plugins-reference, "Standard layout"): "A `CLAUDE.md` at the plugin root isn't loaded as context", and no hook event fires on plugin install or update. Docs (memory, "User-level rules"): "Personal rules in `~/.claude/rules/` apply to every project on your machine." A SessionStart hook would have the same scope as the guard hooks (every project with a user-scope install), but it depends on Git Bash on Windows (D-001) and fails silently. `force-for-plugin` "Overrides the user's `outputStyle` setting". Docs (memory): rules without `paths` frontmatter "are loaded at launch", but user and project rules don't override each other ("Claude may follow either one"), so the global file defers to the project's CLAUDE.md where it is more specific and bootstrap must not write contradicting lines. Draft: 16 lines, est. 390–450 tokens, loaded in every session, on top of D-015's 743 |
| D-030 | Project `CLAUDE.md`: 150 lines is the hard cap, and bootstrap's 80 lines stays the target (S5T3) | Every line loads on every turn |
| D-031 | A hook that blocks edits to "generated / do not edit" files (G8) is a follow-up, not part of S5T1 | Not needed to define the layers. G8 stays a written rule for now. Logged in the Backlog below |
| D-032 | **Global test:** stack-independent, and either (a) it appears in every repo examined, or (b) it can come up in any kind of task and breaking it can do hard-to-undo damage | Review found that the first test ("every task **and** hard to undo") excluded G1, G4, G5 and G12. (b) was first worded "applies to every task", which G3, G10 and G11 don't literally meet. (a) is the ticket's own test. (b) admits safety rules such as G10 and G11 that not every repo states |
| D-033 | G1 (explore first) and G2 (plan and wait) stay **Global**, although neither cleanly passes D-032 | G1: only M states it, F and P are inferred; every other rule depends on having read the repo (alternative: `bootstrap` and `plan-feature`). G2: the ticket itself names "planning before implementing" as a Global example, and it's a working agreement between the user and Claude, not a repo fact. Only F states it (for big changes). The template already ships it to every bootstrapped repo. The alternative is keeping it in `plan-feature` only |
| D-034 | The enforced rules H1–H10 (guard hooks and deny rules) are **Global**-layer rules; "enforced" is a mechanism, not a fourth layer | They are stack-independent and pass D-032 (b). Their delivery is narrower today (plugin scope for hooks, bootstrapped projects for deny rules); widening it is S5T4. Keeps S5 at three layers so every rule has exactly one |

Correction to the "Verified schemas → Plugin default settings" notes: the current plugins reference
doesn't list which keys a plugin `settings.json` honors, so that note is now marked unverified in place.
D-029 doesn't depend on it.

## S5T3 decisions (AL-910, project discovery skill)

D-035 to D-037 are taken by S5T2 (AL-909), so S5T3 starts at D-038.

| # | Decision | Why |
|---|---|---|
| D-038 | Discovery (K1, K2) is a new **`project-discovery`** skill; `bootstrap` is unchanged. This replaces "`bootstrap` (S5T3 extends it)" in the layer map's K1 and K2 rows | The ticket names `skills/project-discovery/SKILL.md` and allows writes to the project `CLAUDE.md` only. `bootstrap` also writes settings, rules, hooks and a verify skill, and renders `CLAUDE.md` from a template, which can't merge into an arbitrary existing file |
| D-039 | `project-discovery` is **model-invocable**, an exception to "skills with side effects set `disable-model-invocation`" | The ticket asks for it to load when work starts in a new repo or a project file is requested. Safeguards: it stops for approval after discovery and again before writing; `allowed-tools` pre-approves only Read, Glob, Grep and `git status / log / ls-files / rev-parse`, so every write and every other command still needs permission (enforced by `test_project_discovery_preapproves_only_read_only_tools`). Cost: its description adds an estimated ~45 tokens per session (not measured) |
| D-040 | Phase 3 never installs anything and never touches a configured database. A test suite that needs a non-isolated DB runs only against a disposable local instance (no volume, `127.0.0.1`, removed afterwards) after the developer explicitly agrees | Ticket edge cases. A command that fails because of the environment is recorded `(unverified: <reason>)` instead of being fixed by installing, because installing is a network call and writes files |

## Resolved items
- **uv**: wasn't installed. With the user's approval, it was installed per-user via the official installer
  (uv 0.13.7 in `~/.local/bin`, which isn't yet on the PATH of already-open shells). `uv sync` passes.
- **Git identity**: none was configured. A repo-local `user.name`/`user.email` was set for this repo only.
- **Line endings**: git converts LF to CRLF on this machine, which would break `sh` scripts on macOS.
  `.gitattributes` forces LF for all text files.

## Backlog (log only, don't build)
- See plan.md §5.
- **`testing` skill** (AL-908, K9 and K10): bug-fix-first workflow and stack-independent test quality
  rules. Needs a ticket.
- **G8 hook** (AL-908, D-031): block edits to files with a "generated / do not edit" header.
- **`ruff_on_edit.py` scope** (AL-908, K16): run only when the project configures ruff, so it can't
  reformat a repo that doesn't use it (S5T2).
