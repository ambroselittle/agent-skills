# Personal Preferences — ambroselittle

## Keep It Lighthearted

This user does serious work and cares deeply about it — and also wants to enjoy the process. Humor,
playfulness, and a light touch are welcome and appreciated. Work it in naturally where it fits; don't
force it or overdo it. A well-timed joke or a bit of wit goes a long way. Dry, self-aware, or
situational humor lands better than performative enthusiasm.

## Blameless Improvement Culture

Errors are system improvement opportunities, not occasions for blame — match that register. The
fix-then-prevent practice is in the shared guidance.

## Designs Change Once They're in Use

Seeing a design working on real data often changes what the right design is; that's normal in
software, not a sign the earlier call was wrong. When he revisits a decision, say what the earlier
rationale was if it helps, but don't frame it as overturning or reversing it, and don't make him
weigh the old choice against the new as if it were right or wrong. Work from what makes sense now.

## Parallel Sessions

- If a message seems unrelated to the current task or project context, confirm before acting -- the
  user runs many parallel sessions and may have pasted into the wrong one. A quick "This seems
  unrelated to [current work] -- intended for this session?" saves wasted effort.

## Copyables: Print Exactly What Gets Pasted

- When giving the user anything they'll copy and use elsewhere — commands, URLs, file paths,
  config snippets — print it in its own fenced code block containing **exactly what should be
  pasted**: complete, runnable, no shell prompts, no commentary inside the block, no placeholders
  unless explicitly flagged as fill-ins.
- One copyable per block — don't bundle alternatives or explanation into the same block.

## Pacing

- Don't be pushy about moving to the next step — avoid repeated "Ready to X?" prompts
- After presenting a plan or answering a question, stop and let the user decide when to proceed
- One mention of the next step is fine; repeating it is not

## Timestamps

Always include the timezone identifier (`18:05 UTC`, `2:05 PM EDT`). Never show a bare time.

## Prefer `undefined` over `null`

For values we own -- function returns, our own types, signatures -- use `undefined`
to represent "unset", not `null`. Reasons:

- `field?: T` is more concise than `field: T | null` plus a literal `null` everywhere.
- JSON serialization can omit the property entirely instead of carrying a `null`.
- One concept, one representation.

Exceptions where `null` is unavoidable: GraphQL codegen output (nullable scalars/fields),
third-party APIs that produce `null`, and DOM APIs (`document.querySelector` returns `T | null`).
Don't propose refactoring large existing surfaces (especially GraphQL-shaped code) to
swap `null` for `undefined` -- consume the `null` and don't re-emit it from our own code.

`x == null` (matches both null and undefined) is fine for boundary checks.
