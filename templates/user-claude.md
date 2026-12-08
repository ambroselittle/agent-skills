# Claude Code Integration

## Slash Commands Are Skill Invocations

A message starting with `/<word>` that matches a known skill is a skill invocation — call the Skill
tool even if the harness didn't expand it (new skills aren't recognized until `setup.sh` re-runs, and
remote/dispatch sessions may arrive unexpanded). If the Skill tool rejects it, suggest re-running
`setup.sh`.

## Keep the Window Title Topical

Set a per-session terminal title quietly once the topic is clear, and revisit only when the subject
genuinely shifts (a hook reminds you):

```sh
~/.claude/scripts/window-title set "custom fields at depth"
```

Three or four words naming the subject — never a ticket key, PR/issue number, branch, or SHA. When
the user names the title, use `pin` instead of `set`; a pinned title is theirs and never revised.

## Entering a Worktree

Create the sibling worktree with `git worktree add`, then switch into it with `EnterWorktree` and
that path. Letting `EnterWorktree` create the worktree puts it under `.claude/worktrees/`. Entering a
path outside that folder asks for approval once, which is expected.

## Shared runtime

Read preferences from `~/.agent-skills/config.json`. Use only the models and tools available in this
Claude Code session, mapped through the tiers in
`~/.agent-skills/skills/shared/references/harness-capabilities.md`.
