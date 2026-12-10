"""Enforce build-plan.md §2 design principles on the shipped plugin files."""

from __future__ import annotations

import json
import re
from pathlib import Path

import pytest
from conftest import PACK_PY, PLUGIN

SKILLS = sorted((PLUGIN / "skills").glob("*/SKILL.md"))
AGENTS = sorted((PLUGIN / "agents").glob("**/*.md")) if (PLUGIN / "agents").exists() else []
SIDE_EFFECT_SKILLS = {"bootstrap", "plan-feature", "audit", "commit"}
FORBIDDEN_AGENT_FIELDS = {"hooks", "mcpServers", "permissionMode", "initialPrompt"}
RESERVED_SKILL_NAMES = {"code-review", "verify", "simplify"}


def frontmatter(path: Path) -> dict[str, str]:
    text = path.read_text(encoding="utf-8")
    assert text.startswith("---\n"), f"{path}: frontmatter must open on line 1"
    block = text.split("---\n", 2)[1]
    fields = {}
    for line in block.splitlines():
        m = re.match(r"^([A-Za-z_-]+):\s*(.*)$", line)
        if m:
            value = m.group(2).strip()
            if len(value) >= 2 and value[0] == value[-1] and value[0] in "\"'":
                value = value[1:-1]
            fields[m.group(1)] = value
    return fields


def ids(paths):
    return [p.relative_to(PLUGIN).as_posix() for p in paths]


@pytest.mark.parametrize("path", SKILLS + AGENTS, ids=ids(SKILLS + AGENTS))
def test_description_is_short_and_has_use_when(path):
    desc = frontmatter(path).get("description", "")
    assert 0 < len(desc) <= 200, f"{len(desc)} chars"
    assert "Use when" in desc or "use when" in desc or "Use proactively" in desc
    assert "<" not in desc and ">" not in desc


@pytest.mark.parametrize("path", SKILLS, ids=ids(SKILLS))
def test_skill_md_at_most_150_lines(path):
    assert path.read_text(encoding="utf-8").count("\n") <= 150


@pytest.mark.parametrize("path", SKILLS, ids=ids(SKILLS))
def test_side_effect_skills_disable_model_invocation(path):
    fm = frontmatter(path)
    name = fm.get("name", path.parent.name)
    assert name not in RESERVED_SKILL_NAMES
    if name in SIDE_EFFECT_SKILLS:
        assert fm.get("disable-model-invocation") == "true"


@pytest.mark.parametrize("path", AGENTS, ids=ids(AGENTS))
def test_agents_avoid_ignored_fields(path):
    assert not FORBIDDEN_AGENT_FIELDS & set(frontmatter(path))


def test_verify_template_stays_model_invocable():
    fm = frontmatter(PACK_PY / "skills" / "verify" / "SKILL.md")
    assert fm["name"] == "verify"
    assert "disable-model-invocation" not in fm
    assert len(fm["description"]) <= 200


@pytest.mark.parametrize(("rule", "limit"), [("python.md", 25), ("testing.md", 20)])
def test_rule_files_are_short_and_path_scoped(rule, limit):
    path = PACK_PY / "rules" / rule
    assert path.read_text(encoding="utf-8").count("\n") <= limit
    assert "paths" in frontmatter(path)


def test_hooks_json_uses_launcher_timeouts_and_fail_open():
    hooks = json.loads((PLUGIN / "hooks" / "hooks.json").read_text(encoding="utf-8"))["hooks"]
    for event, groups in hooks.items():
        for group in groups:
            for handler in group["hooks"]:
                assert handler["timeout"] <= 10
                assert '"${CLAUDE_PLUGIN_ROOT}/hooks/scripts/py"' in handler["command"]
                if event == "PreToolUse":
                    assert handler["onFailure"] == "continue"


AGENT_TABLE = {  # build-plan.md §2.1 (+ PowerShell twin for Bash, decision C-1)
    "architect": ("opus", {"Read", "Grep", "Glob"}),
    "security-auditor": ("opus", {"Read", "Grep", "Glob"}),
    "product-designer": ("sonnet", {"Read", "Grep", "Glob"}),
    "code-reviewer": ("sonnet", {"Read", "Grep", "Glob", "Bash", "PowerShell"}),
    "test-runner": ("haiku", {"Read", "Grep", "Glob", "Bash", "PowerShell"}),
}
REPORT_HEADINGS = ["## Summary", "## Findings", "## Open questions", "## Not checked"]


def test_all_planned_agents_exist():
    assert {p.stem for p in AGENTS} == set(AGENT_TABLE)


@pytest.mark.parametrize("path", AGENTS, ids=ids(AGENTS))
def test_agent_matches_plan_table(path):
    fm = frontmatter(path)
    model, tools = AGENT_TABLE[fm["name"]]
    assert fm["model"] == model
    assert {t.strip() for t in fm["tools"].split(",")} == tools


@pytest.mark.parametrize("path", AGENTS, ids=ids(AGENTS))
def test_agent_body_is_short_and_read_only(path):
    body = path.read_text(encoding="utf-8").split("---\n", 2)[2]
    assert body.count("\n") <= 60
    assert "cannot edit files" in body or "must not edit files" in body or "must not modify" in body
    assert "none of the parent conversation" in body


@pytest.mark.parametrize(
    "path",
    [a for a in AGENTS if a.stem != "test-runner"],
    ids=ids([a for a in AGENTS if a.stem != "test-runner"]),
)
def test_specialists_inline_shared_report_format(path):
    body = path.read_text(encoding="utf-8")
    for heading in REPORT_HEADINGS:
        assert heading in body
    assert "[Critical|Warning|Suggestion]" in body
    assert "400 words" in body


def test_only_code_reviewer_is_proactive():
    proactive = {p.stem for p in AGENTS if "proactively" in frontmatter(p)["description"].lower()}
    assert proactive == {"code-reviewer"}


@pytest.mark.parametrize("path", SKILLS, ids=ids(SKILLS))
def test_skill_subagent_references_exist(path):
    text = path.read_text(encoding="utf-8")
    for ref in re.findall(r'subagent_type: "foundry:([a-z-]+)"', text):
        assert ref in AGENT_TABLE, ref
    if "subagent_type" in text:
        assert "not a fork" in text or "never forks" in text


def test_all_planned_skills_exist():
    expected = {
        "bootstrap",
        "plan-feature",
        "system-design",
        "threat-model",
        "product-brief",
        "review-diff",
        "audit",
        "commit",
        "project-discovery",
    }
    assert {p.parent.name for p in SKILLS} == expected


def test_project_discovery_preapproves_only_read_only_tools():
    """S5T3 (D-039): it loads on its own, so nothing that writes or runs is pre-approved."""
    fm = frontmatter(PLUGIN / "skills" / "project-discovery" / "SKILL.md")
    assert "disable-model-invocation" not in fm
    read_only_git = {"status", "log", "ls-files", "rev-parse"}
    for tool in re.findall(r"\w+(?:\([^)]*\))?", fm["allowed-tools"]):
        name, _, arg = tool.partition("(")
        if name in {"Read", "Glob", "Grep"} and not arg:
            continue
        assert name in {"Bash", "PowerShell"}, tool
        words = arg.rstrip(")").split()
        assert words[0] == "git" and words[1] in read_only_git and words[2:] == ["*"], tool


def test_shell_scripts_have_lf_line_endings():
    for script in [PLUGIN / "hooks" / "scripts" / "py"]:
        assert b"\r\n" not in script.read_bytes()


def test_marketplace_source_matches_readme():
    """foundry.config.json drives what bootstrap writes; README must advertise the same repo."""
    config = json.loads((PLUGIN / "foundry.config.json").read_text(encoding="utf-8"))
    market = json.loads(
        (PLUGIN.parents[1] / ".claude-plugin" / "marketplace.json").read_text(encoding="utf-8")
    )
    assert config["marketplace_name"] == market["name"]
    source = config["marketplace_source"]
    if source is None:
        return
    readme = (PLUGIN.parents[1] / "README.md").read_text(encoding="utf-8")
    if source["source"] == "github":
        assert re.fullmatch(r"[A-Za-z0-9-]+/[A-Za-z0-9._-]+", source["repo"]), source
        assert f"/plugin marketplace add {source['repo']}" in readme
        assert f'"repo": "{source["repo"]}"' in readme
    else:
        assert source["source"] == "git" and source.get("url"), source
