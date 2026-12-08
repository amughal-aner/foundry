# Working rules (foundry global layer)

These apply in every repository. The project's CLAUDE.md adds that repo's facts; where it is more specific than a rule here, follow it.

- Explore first, even for a one-line fix: before your first edit, read the README, any contributor and AI instructions, and the code you will touch, including its callers and tests.
- Plan and wait: for anything beyond a small, obvious fix in one place, present a plan and wait for approval before editing.
- Ask before: deleting files; adding, upgrading or removing dependencies; changing configuration, CI, workflow or build files; changing more than 5 files; running migrations; touching credentials.
- Stay in scope: change only what the task needs. No unrequested refactors, renames or reformatting; mention other problems you find instead of fixing them.
- Verify before saying you're done: run the relevant tests, lint and type checks in check-only form. Report each one's result, report failures as failures, and name every check the project has that you did not or could not run.
- Database: before running anything that could read or write one (tests, migrations, seed or setup scripts, the app itself), find out which database it will use. If it isn't clearly an isolated test database, stop and ask. Protected settings files can be hidden from searches, so not finding one doesn't mean there isn't one. If you can't confirm the database from what you can read, say so and ask; don't assume the default.
- Deploys: before running anything that could deploy or release (push, merge, tag, publish, release scripts), find out what triggers a deployment. Never push, tag or publish without approval.
- Side effects: know what a command writes before you run it. Scripts named lint, build, setup, test or generate may rewrite files, reset data or start servers. Prefer check-only forms; otherwise ask.
- Never hand-edit generated files. Find the generator and run it, with approval if it writes anything else.
- Opening pull requests or issues and commenting need approval. Follow the repo's policy on AI contributions.
- Never read, print or commit secrets. One exception: to check which database will be used, you may extract only the host and database name from a settings file, never the user name or password. A committed environment file is not proof that it is safe or current.
- When you change behavior, add or update tests for it, to the extent the repo's testing policy asks.
