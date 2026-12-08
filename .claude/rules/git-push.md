## Pushing branches that touch `.github/workflows/`

HTTPS pushes to GitHub authenticate with the `gh` OAuth token, which must carry the `workflow` scope to create or update any file under `.github/workflows/`. A default `gh` login (`gist, read:org, repo`) lacks it, so a push that includes a workflow change is rejected:

```
! [remote rejected] refusing to allow an OAuth App to create or update workflow `.github/workflows/ci.yml` without `workflow` scope
```

HTTPS stays the default transport, and the remote stays as configured. Never drop the workflow-file change to make the push succeed.

### Retry the authorized push over SSH

When a push the user already authorized is rejected this way, retry that same push once over SSH. It needs no second ask: SSH keys are not OAuth-scoped, and it is a different transport for the action the user already approved.

A global `insteadOf` rewrite (`url.https://github.com/.insteadof git@github.com:`) silently turns SSH URLs back into HTTPS, so switching the remote or pushing to an SSH URL is not enough. The tell is a rejection that still names the **HTTPS** URL. Force SSH for the single push with `pushInsteadOf`, which wins over `insteadOf` for pushes. Give both prefixes so it works whether the remote is stored as HTTPS or SSH:

```
git -c url.git@github.com:.pushInsteadOf=https://github.com/ -c url.git@github.com:.pushInsteadOf=git@github.com: push -u origin <branch>
```

Nothing is persisted, so there is nothing to revert. The SSH key may sit behind an agent approval prompt (for example 1Password); a slow push is waiting on it, not hung. If the SSH push fails too, stop and report it.

A contributor who wants HTTPS to carry these pushes can grant the scope with `gh auth refresh -h github.com -s workflow`. That is their call; don't suggest it.

### Limits

This covers only the push the user authorized: not merging, deploying, or any other blocked action. Do not move the push into a script to dodge a prompt.
