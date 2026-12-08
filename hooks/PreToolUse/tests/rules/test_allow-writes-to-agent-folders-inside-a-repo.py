"""Tests for rule: Allow writes to agent folders inside a repo."""

import pytest

from engine import evaluate

RULE_DESCRIPTION = (
    "Allow writes to agent folders inside a repo — .claude/ and .agents/ at any depth"
)
RULE_ID = "allow-write-repo-agent-dirs"

REPO = "/repo/myproject"


def _payload(tool_name, tool_input, cwd=REPO):
    return {"tool_name": tool_name, "tool_input": tool_input, "cwd": cwd}


def test_match(rule):
    """Write tool to .claude/settings.json inside a repo is allowed."""
    payload = _payload("Write", {"file_path": f"{REPO}/.claude/settings.json"})
    result = evaluate(payload, [rule], repo_root=REPO)
    assert result["decision"] == "allow"


def test_no_match(rule):
    """Write tool to a regular file outside the agent folders is not matched."""
    payload = _payload("Write", {"file_path": f"{REPO}/src/main.py"})
    result = evaluate(payload, [rule], repo_root=REPO)
    assert result["decision"] == "proceed"


@pytest.mark.parametrize(
    "rel",
    [
        ".claude/skills/my-skill/SKILL.md",
        ".agents/skills/my-skill/SKILL.md",
        ".claude/rules/custom.md",
        "packages/api/.claude/skills/x/SKILL.md",
        "packages/api/.agents/skills/x/SKILL.md",
    ],
)
def test_boundary_agent_folders_at_any_depth(rule, rel):
    """.claude/ and .agents/ are allowed at the repo root and in nested packages."""
    payload = _payload("Edit", {"file_path": f"{REPO}/{rel}"})
    result = evaluate(payload, [rule], repo_root=REPO)
    assert result["decision"] == "allow"


def test_boundary_bash_write(rule):
    """A Bash write into a repo .agents/ folder is allowed."""
    payload = _payload("Bash", {"command": "cp /tmp/SKILL.md .agents/skills/new-skill/SKILL.md"})
    result = evaluate(payload, [rule], repo_root=REPO)
    assert result["decision"] == "allow"


def test_boundary_outside_repo_not_matched(rule, tmp_path):
    """Outside a git repo the rule does not fall back to cwd — e.g. a session in ~."""
    home = str(tmp_path)
    payload = _payload("Write", {"file_path": f"{home}/.claude/settings.json"}, cwd=home)
    result = evaluate(payload, [rule], repo_root=None)
    assert result["decision"] == "proceed"


def test_boundary_other_repo_not_matched(rule):
    """An agent folder in a different repo than the session's is not matched."""
    payload = _payload("Write", {"file_path": "/repo/other/.claude/settings.json"})
    result = evaluate(payload, [rule], repo_root=REPO)
    assert result["decision"] == "proceed"


def test_boundary_lookalike_not_matched(rule):
    """A folder that only starts with .claude is not matched."""
    payload = _payload("Write", {"file_path": f"{REPO}/.claude-backup/x.md"})
    result = evaluate(payload, [rule], repo_root=REPO)
    assert result["decision"] == "proceed"


def test_boundary_read_not_matched(rule):
    """Read tool on .claude/ is not matched — this is a write-path rule."""
    payload = _payload("Read", {"file_path": f"{REPO}/.claude/settings.json"})
    result = evaluate(payload, [rule], repo_root=REPO)
    assert result["decision"] == "proceed"
