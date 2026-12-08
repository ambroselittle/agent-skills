# PreToolUse Hook Engine

A rule-based engine shared by Claude Code and Codex. Claude's `interpreter.py`
returns its native decisions. Codex's `codex_adapter.py` translates supported tool
inputs and returns only explicit PreToolUse denials.

Codex installs its own snapshot of the same engine/rules from this source; it
does not require Claude to be installed. Keep policy changes in the engine, not
duplicated in either adapter. Codex leaves approvals to native permissions and
automatic review: `allow`, `proceed`, and `ask` defer without a hook decision.
Codex cannot force an approval prompt for an `ask` rule; a native sandbox allowance
can therefore run without a prompt. Unsupported tools or patch syntax defer to
native permissions. Evaluation failures block PreToolUse with exit 2. Hooks do
not inspect later input to a running shell or hosted tools. The bounded metadata
log must never include command text or file contents. Setup selects an already
installed Python 3.12+ runtime and exposes it at `~/.agent-skills/scripts/python`.

## Architecture

```
pre-tool-use.sh          # Entry point (registered in settings.json)
  └─ engine/
       ├─ interpreter.py  # Reads stdin JSON, loads rules, calls evaluate()
       ├─ engine.py       # Core evaluator: runs all rules, applies priority
       ├─ resolver.py     # Path normalization and glob matching
       └─ operations/     # Per-operation matchers
            ├─ common.py      # Shared utilities (_tokenize, _split_subcommands)
            ├─ bash.py        # bash-safe (denylist of unsafe commands)
            ├─ filesystem.py  # read-path, write-path, write-content, delete-path
            ├─ git.py         # git-force-push, git-reset-hard, git-push-direct
            └─ gh.py          # gh-pr-merge, gh-api
```

## Decision Priority

All rules are evaluated against every tool call. The highest-priority match wins:

1. **deny** — block the tool call, return reason
2. **ask** — prompt the user for confirmation
3. **allow** — permit silently (no prompt)
4. **proceed** — no rule matched; defer to Claude Code's built-in permissions

## Rule Types

Rules in `rules.json` match by either:

- **`operation`** — a named operation handler (e.g. `read-path`, `git-force-push`, `bash-safe`)
- **`pattern`** — a regex matched against Bash commands or file paths

### Anchoring a command in a `pattern`

A `pattern` is searched across the whole raw command, so a bare command name matches inside
other words (`rm` in `terraform`) and flags (`--rm`). Anchor it as a command word with
`(?<![\w.-])rm(?=\s)` (this still allows `/bin/rm` and `\rm`), limit its arguments to
`[^&|;\n]*` so the match cannot run into a later `&&`, `;`, or `|` command, and end a target
with `(?=[\s"';&|)]|$)` rather than `\s|$`. The `block-rm-*` rules are the reference.

### Path matching is case-insensitive by default

macOS filesystems are case-insensitive — `.ENV` and `.env` are the same file — so exact-case
matching would let casing bypass every path-based rule. All `paths` globs on filesystem
operations (`read-path`, `write-path`, `write-content`, `delete-path`) therefore match
case-insensitively. A rule can opt out with `"case-sensitive": true`.

### Repo-anchored rules and exclusions

Unanchored `paths` (no leading `~` or `/`) resolve against the git repo root, or against
cwd when the session is not in a repo. Filesystem rules accept two more options:

- `"require-repo": true` — the rule matches only inside a git repo, so it never falls back
  to cwd. `allow-write-repo-agent-dirs` uses this so a session started in `~` cannot match
  `~/.claude/`.
- `"exclude-paths": [...]` — globs (same syntax as `paths`) that the rule skips.
  `ask-write-user-agent-dirs` uses this to leave Claude Code's own plan, memory, and job
  scratch files alone.

Agent folders: `.claude/` and `.agents/` anywhere inside the session's repo are allowed;
`~/.claude/` and `~/.agents/` ask, and the ask wins even when `~` is itself a repo.
Claude Code still applies its own [protected-path](https://code.claude.com/docs/en/permission-modes#protected-paths)
handling to `.claude/`: plan mode ignores hook allows for edits, and auto mode sends these
writes to its classifier.

### How Bash commands are turned into paths

The filesystem operations do not scan the raw command string for anything path-shaped. They
extract candidates deliberately (`_bash_candidates` and `_redirect_targets` in
`operations/filesystem.py`), so prose, patterns, and quoted content never trip a path rule:

- Heredoc bodies are stripped before tokenizing. Content written through `cat <<EOF` is data,
  not an argument. Python `open("...")` calls are still scanned in the unstripped command.
- Only positional arguments of known read/write/delete commands count. Flag values are dropped
  using a per-command table (`tail -f` follows, `grep -f` names a file), and `--` ends options.
- For grep, rg, sed, and awk the first positional is the pattern or program, so it is dropped
  unless the pattern came through `-e` / `-f`. BSD `sed -i ''` is understood.
- Stdin and stdout redirects come from a tokenizer that treats `<` and `>` as punctuation only
  when unquoted. `"<tag>"` stays a word; `2>&1`, `<<<`, and `<(...)` are never file targets.
- A bare token is a path if it has a slash, a glob character, or a leading dot, or if it exists
  on disk relative to the working directory (`cd` between subcommands is tracked). Writes and
  deletes also accept a bare dotted name, since they may create the file. When `cd` cannot be
  resolved statically, the dotted-name heuristic applies to reads as well.

## Adding a New Rule

1. Add the rule to `rules.json` with a unique `description`
2. Create `tests/rules/test_<slug>.py` with `test_match`, `test_no_match`, and at least one `test_boundary*`
3. Set `RULE_DESCRIPTION` in the test to match the rule's `description` exactly
4. Run `uvx pytest hooks/PreToolUse/tests/` — the convention checker will catch missing tests

Slug derivation: lowercase, hyphens, truncated at first `—` or `(`.

## Personal machine-local overlay

`~/.agent-skills/local-rules.json` is a personal, uncommitted source of
**additive** rules, merged into the global set at evaluation time
(`load_user_local_rules` in `engine.py`, wired in `interpreter.py`). Use it for
private rules — e.g. org- or employer-specific command blocks — that should not
live in this shared repo. The file mirrors the per-repo override shape, but its
entries are full rule objects rather than relax-only overrides:

```json
{
  "hooks": {
    "PreToolUse": {
      "rules": [
        {
          "id": "lc-block-prod-aws-profile",
          "pattern": "(?:--profile[=\\s]+|AWS_PROFILE=)production-",
          "action": "deny",
          "reason": "prod access is human-initiated only"
        }
      ]
    }
  }
}
```

Overlay rules are exempt from the `rules.json` convention checker (they are not
in this repo). An absent overlay adds no rules. Claude ignores malformed overlays;
Codex blocks PreToolUse evaluation; cached PermissionRequest calls always defer.
Distinct from the per-repo `.agent-skills/config.json`, which only _relaxes_ existing denies.

## Testing

```bash
uvx pytest hooks/PreToolUse/tests/ -v
```

`test_verify_rule_conventions.py` enforces that every rule has a test file with the required functions.
