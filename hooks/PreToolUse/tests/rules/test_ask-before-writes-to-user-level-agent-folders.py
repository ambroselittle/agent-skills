"""Tests for rule: Ask before writes to user-level agent folders."""

import json
from pathlib import Path

import pytest

from engine import evaluate

RULE_DESCRIPTION = (
    "Ask before writes to user-level agent folders — "
    "~/.claude/ and ~/.agents/ hold global skills, settings, and hooks"
)
RULE_ID = "ask-write-user-agent-dirs"

RULES_JSON = Path(__file__).parents[2] / "rules.json"


@pytest.fixture
def home(tmp_path, monkeypatch):
    monkeypatch.setenv("HOME", str(tmp_path))
    return str(tmp_path)


def _payload(tool_name, tool_input, cwd):
    return {"tool_name": tool_name, "tool_input": tool_input, "cwd": cwd}


def test_match(rule, home):
    """Writing a user-level skill asks."""
    payload = _payload("Write", {"file_path": f"{home}/.claude/skills/x/SKILL.md"}, "/repo/p")
    result = evaluate(payload, [rule], repo_root="/repo/p")
    assert result["decision"] == "ask"


def test_no_match(rule, home):
    """A repo-level .claude/ folder does not ask."""
    payload = _payload("Write", {"file_path": "/repo/p/.claude/skills/x/SKILL.md"}, "/repo/p")
    result = evaluate(payload, [rule], repo_root="/repo/p")
    assert result["decision"] == "proceed"


def test_boundary_agents_dir(rule, home):
    """~/.agents/ asks too, including through a Bash write."""
    payload = _payload("Bash", {"command": f"cp SKILL.md {home}/.agents/skills/x/"}, "/repo/p")
    result = evaluate(payload, [rule], repo_root="/repo/p")
    assert result["decision"] == "ask"


@pytest.mark.parametrize(
    "rel",
    [
        ".claude/plans/my-plan.md",
        ".claude/projects/-repo-p/memory/notes.md",
        ".claude/jobs/abc123/tmp/scratch.txt",
    ],
)
def test_boundary_claude_owned_files_excluded(rule, home, rel):
    """Claude Code's own plan, memory, and job scratch files do not ask."""
    payload = _payload("Write", {"file_path": f"{home}/{rel}"}, "/repo/p")
    result = evaluate(payload, [rule], repo_root="/repo/p")
    assert result["decision"] == "proceed"


def test_boundary_ask_beats_repo_allow_when_home_is_a_repo(home):
    """With a dotfiles repo at ~, ~/.claude/ still asks over the repo-level allow."""
    rules = json.loads(RULES_JSON.read_text())["hook-rules"]
    payload = _payload("Write", {"file_path": f"{home}/.claude/settings.json"}, home)
    result = evaluate(payload, rules, repo_root=home)
    assert result["decision"] == "ask"
