---
name: start-branch
description: Start new work in its own branch and sibling worktree, branched from whatever is checked out where the skill runs - name the branch <base>-worktree-<name>, add the worktree at ../<project>-worktree-<name>, record the base in git config for finish-branch, write a brief, and open a new Claude session there in agterm. With only a branch or a name and no task, it runs one script and stops, with no research. Use whenever the user asks to start, open or spin up a branch or worktree for some work, to "do this in a worktree", or to run an existing branch in a separate worktree, even if they don't name the skill. Also use it for any development work when the project's CLAUDE.md says work happens in worktrees. The current session hands the work off instead of doing it itself.
---

# Start branch

Each piece of work gets its own branch, its own worktree folder next to the project, and its own Claude session. Parallel work stays isolated, the checkout you started from stays as it was, and each session can resume after a restart. When the work is done, the `finish-branch` skill lands it back on the branch it came from.

All the fixed steps are in one script, `scripts/start_branch.py` in this skill's directory. Run it from the checkout the user is in.

Questions, explanations, reviews and git housekeeping stay in the current session. So does work the user explicitly asks to do here.

## First: plain or task?

- **Plain**: the user gives only a branch or a name ("start-branch feature/login", "run main-worktree-retry in a worktree", "new worktree called login-e2e") and says nothing about what to do there. Use *Plain mode*.
- **Task**: the user also says what the work is, or this conversation holds work to hand over. Use *Task mode*.

When it is not clear, use plain mode. With no branch and no name at all, ask for one in a single question; don't guess one from the code.

## Plain mode

Run the script once, report, and stop:

```bash
python3 <this-skill-directory>/scripts/start_branch.py --branch <existing-branch>   # an existing branch
python3 <this-skill-directory>/scripts/start_branch.py --name <name>                # a new branch from the current one
```

Add `--base <branch>` only when the user names the base. That is all. In plain mode, don't:

- read the project's docs, code, commits or the branch's diff;
- run setup (installs, builds, env files) or look for setup steps;
- write or edit the brief: the script writes a no-task brief that tells the new session to wait for the user.

Then report from the JSON (see *Results*) in a few lines. A `blocked` result is reported as it is; never fix it yourself. On `need-base`, ask the user for the base and run the script again with `--base`.

## Task mode

1. **Check.** Run the script with `--check` (plus `--name` or `--branch`, and `--base` if named). It creates nothing and prints the branch, base and worktree path. Pick a short kebab-case `<name>` that describes the work, such as `usecases-split` or `login-e2e`. On `blocked`, report and wait for the user (see *Results*).
2. **Write the brief** to a file in your scratchpad. It contains:
   - the user's request, verbatim;
   - the branch, the base and the absolute worktree path from the check;
   - the context from this conversation the new session needs: decisions made, constraints, related work;
   - the setup still to do before working (installing dependencies, building), with the commands from the project's CLAUDE.md, AGENTS.md or README. A fresh worktree has only tracked files, so anything gitignored is missing;
   - that `finish-branch` lands the branch on its base when the work is done.
3. **Run** the same command without `--check` and with `--brief <file>`. The script copies the file to `.handoffs/brief-000.md`.
4. **Cheap setup** (only in task mode): if the project's docs name cheap, local steps (linking skills, copying an example env file), run them in the new worktree. Leave slow installs to the brief.
5. Report from the JSON.

## What the script does

1. Checks, and creates nothing until all pass:
   - the layout is the usual one (not bare, common dir `.git`, not a submodule);
   - for `--name`: the base exists, and the branch does not exist locally or on a remote;
   - for `--branch`: the branch exists locally or on exactly one remote, and is not checked out in another worktree;
   - the worktree folder does not exist, and no worktree is registered at that path.
2. Adds the worktree (`git worktree add`, with `-b` for a new branch, or `--track -b` for a branch that is only on a remote).
3. Records the base in `branch.<branch>.base` for `finish-branch`. For an existing branch it takes the base from `--base`, then that git config, then the reflog's `branch: Created from <base>` when it names another local branch. Else it stops with `need-base` before it creates anything.
4. Adds `.handoffs/` and `.peer-chats/` to the worktree's `info/exclude`, never `.gitignore`.
5. Writes `.handoffs/brief-000.md`: a copy of `--brief`, or the no-task brief. Brief 000 starts session 000 of the worktree's handoff chain, whose peer conversation is `.peer-chats/chat-000/` (see `handoff-to-new-session` and `peer-chat`).
6. Inside agterm, opens a session named `<name>` next to the current one without switching to it. The session runs `zsh -ic 'export HANDOFF_SEQ=000; claude "$(cat .handoffs/brief-000.md)"; exec zsh -l'`, so the user's own `claude` function applies and the session stays open after Claude exits. It puts the branch on the session's info line, then waits until `claude` runs there.

## Naming and placement

| What | Pattern | Example (project `shop`, base `main`) |
| --- | --- | --- |
| Branch | `<base>-worktree-<name>` | `main-worktree-login-e2e` |
| Worktree folder | `<parent>/<project>-worktree-<name>`, a sibling of the main checkout | `~/code/shop-worktree-login-e2e` |
| agterm session | `<name>` | `login-e2e` |

The project is the folder name of the main checkout, even when the script runs in a linked worktree, so names don't grow with each level. The base is the current branch unless `--base` names another, so a branch started from another worktree's branch reads as `main-worktree-checkout-worktree-retry`. A base with slashes (`release/2.1`) stays as it is in the branch name.

For `--branch`, the folder name comes from the branch: the part after the last `-worktree-`, else the branch name with `/` replaced by `-`. So `main-worktree-login-e2e` gets `<project>-worktree-login-e2e` and `feature/login` gets `<project>-worktree-feature-login`. The existing branch keeps its name.

If the project's CLAUDE.md or AGENTS.md sets its own naming or location for worktrees, the script does not fit: follow the project's rules by hand with the same checks.

## Results

The script prints one JSON object with `status`, `branch`, `base`, `worktree`, `name` and `notes`:

- `started`: the session runs (`session`, `claudeRunning`). Tell the user the session name, the branch, its base and the worktree path, and any `notes`.
- `created`: outside agterm. The worktree and brief are ready; give the user the `command` to start Claude there.
- `checked`: `--check` passed; nothing was created.
- `need-base` (exit 1): the base of an existing branch is unknown. Nothing was created. Ask the user which branch it came from (this question is allowed in plain mode too), then run the script again with `--base <branch>`. Don't guess it from the code or the commits.
- `blocked` (exit 1): `reasons` says what failed (an existing branch or folder, a branch checked out elsewhere, a missing branch, detached HEAD, an unusual layout), with `branchLastCommit` and `branchAheadOfBase` for an existing branch. Report it and wait. Don't reuse, move, rename, prune, force or delete anything: the user decides whether to reuse the branch or the folder, or pick another name.

`notes` mention uncommitted changes in the current checkout (they are not in the new worktree, which starts from the base's last commit), an unknown base during `--check`, or a session where `claude` did not show up in time.

Tests: `python3 -m unittest discover -s <this-skill-directory>/scripts -p "test_*.py"`.
