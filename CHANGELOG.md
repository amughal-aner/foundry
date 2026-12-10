# Changelog

All notable changes to the foundry plugin. Versions follow [SemVer](https://semver.org/); the
version lives only in `plugins/foundry/.claude-plugin/plugin.json`.

## Unreleased

### Added
- **Framework layer map** (`docs/layer-map.md`, AL-908 / S5T1): classifies every rule as Global
  (G1–G12, plus enforced H1–H10 with their current delivery scope), Skill (K1–K16) or Project. Built
  from read-only discovery of three repos (`docs/discovery/`), in which every fact carries an ID and an
  upstream `file:line`. An inventory appendix gives each fact and foundry rule exactly one layer.
  Includes a draft global file (est. 390–450 tokens).
- Decisions D-027 to D-034, accepted by the tech lead on 2026-12-07.
- Backlog: `testing` skill, G8 hook, `ruff_on_edit.py` scope.
- **`project-discovery` skill** (AL-910 / S5T3): builds a project's `CLAUDE.md` from the repository.
  Phases: read-only discovery, then a checkpoint summary and outline, then a write that merges into an
  existing file and shows the diff, then a check of the commands with only read-only runs, then a
  report. Stops for approval after discovery and before writing, and writes no other file. Loads on
  its own; pre-approves only reads and four read-only git commands. Results:
  `evals/results/2026-12-10-project-discovery.md`. Decisions D-038 to D-040.

The only plugin behavior change so far is the new `project-discovery` skill (S5T3); existing skills,
hooks and agents are unchanged. The template, `commit` skill and Python pack follow-ups are S5T2 and S5T4.

## 0.1.0 (2026-11-10)

First team release.

### Added
- **Marketplace** `foundry` (repo root) with one plugin, `foundry`.
- **`/foundry:bootstrap`**: detects the stack, interviews (≤ 4 questions), shows every file and
  diff, then writes `CLAUDE.md` (≤ 80 lines), merged `.claude/settings.json`, path-scoped rules,
  a format-on-edit hook and a project `verify` skill. Idempotent: a second run changes nothing.
  Adds `extraKnownMarketplaces` / `enabledPlugins` when `foundry.config.json` has a
  `marketplace_source`.
- **Python stack pack**: uv + ruff + pytest + pyright, with poetry / hatch / pip / mypy / black /
  flake8 detection.
- **Guard hooks** (always on): `protect_paths` (`.env*`, `secrets/**`, keys, `.git/`),
  `guard_bash` (destructive `rm`, force/main pushes, hard resets, `git clean -fdx`, `curl | sh`,
  shell reads of `.env`; Bash and PowerShell forms), and `notify` (terminal notifications).
- **Specialist subagents** (read-only): `architect`, `security-auditor`, `product-designer`,
  `code-reviewer`, `test-runner`.
- **Skills**: `plan-feature`, `system-design`, `threat-model`, `product-brief`, `review-diff`,
  `audit`, `commit`.
- **Evals**: a `claude plugin eval` suite (12 cases) generated from the fixture's answer key, and an
  always-on overhead measurement script.
- GitHub Actions CI: tests on Linux, macOS and Windows (Python 3.9 and 3.12) and
  `claude plugin validate` for the plugin and the marketplace.

### Measured
- Always-on overhead: **743 tokens** per session (budget 2,000).
- `threat-model` meets the eval bar (recall = baseline, cost ≤ 1.12× baseline).

### Known limitations
- `system-design` and `product-brief` evals were not run (stopped to save subscription usage, D-021).
- `review-diff` evals need Bash in an OS sandbox, so they run only on macOS, Linux or WSL2 (D-019).
- On Windows, hooks need Git for Windows (Git Bash); without it they degrade to no-ops (D-001).
