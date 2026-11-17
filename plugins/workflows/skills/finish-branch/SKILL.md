---
name: finish-branch
description: Finish a work branch in any git project - find the branch it came from through git (the base start-branch recorded, the reflog, or the <base>-worktree-<name> name), check that the plans and specs it added were implemented and turn whatever wasn't into backlog items when the project keeps them, archive the branch as completed/<branch-name>, move its plans to docs/plans/completed, review and prune ADRs, bring README, CLAUDE.md and other docs in sync with the branch, squash-merge it into its base as one commit, delete the branch, and remove its worktree and folder on disk. Use whenever the user says to finish, close, wrap up, land or merge back a branch or worktree ("finish main-worktree-foo", "merge this back", "we're done with this branch, clean it up", "squash it in and remove the worktree"), even if they don't name the skill.
---

# Finish branch

Lands a finished branch as a single commit on its target and cleans up after it. Nothing is lost on the way:

- Work a plan or spec promised but the branch didn't deliver becomes a backlog item, so it isn't forgotten once the plan is closed.
- The original commits, plans, specs and ADRs included, stay reachable under `completed/<branch-name>`.
- The docs on the target match what the branch did (see [Docs](#docs)).

## Inputs

- **Branch**: the one the user names. If none, use the branch checked out in the current directory, unless it has nothing to land (no commits ahead of any candidate target below); then ask.
- **Target**: the branch to squash into, usually the one the branch was started from. If the user names one, it must exist as a local branch and differ from the branch being finished; if it doesn't, stop and say so. Never swap a target the user named for a recorded or guessed one. Only when the user named none, find it through git, in this order, and stop at the first that gives an existing local branch:
  1. `git config --get branch.<branch>.base`, which `start-branch` records when it creates the branch;
  2. the oldest reflog entry, `git reflog show --format=%gs <branch> | tail -1`, which reads `branch: Created from <base>` (`HEAD` or a commit hash there tells you nothing; reflogs also expire after 90 days by default);
  3. the branch name: `<base>-worktree-<name>` names its base before the last `-worktree-`.

  A target the user named, or one from 1, is used as is; say which one in the preflight summary. If 1 names a branch that no longer exists, say so before going on. A target from 2 or 3 is a guess: ask the user to confirm it. If none gives one, ask, and suggest candidates (the base named in the project's CLAUDE.md, the briefs in `<branch-wt>/.handoffs/brief-*.md` or the older `<branch-wt>/.claude/brief.md`, branches whose `git merge-base` with the branch is closest). Landing on the wrong base is annoying to undo, so never pick one silently from a guess.
- **Main checkout**: in the usual layout it is `dirname "$(git rev-parse --path-format=absolute --git-common-dir)"`, from inside any worktree of the repository. Check that layout during preflight: the repository is not bare (`git rev-parse --is-bare-repository` prints `false`), the common dir is named `.git`, and `git -C <main-checkout> rev-parse --path-format=absolute --git-common-dir` gives the same common dir back. If any check fails (a bare repository, `git init --separate-git-dir`, a submodule), ask the user for the main checkout, or for bare repositories which checkout to run git in. The main checkout is the one folder this skill never removes.

## Docs

Before the squash, the branch's docs must follow these rules. Step 5 applies them, as commits on the branch.

- **Plans go from `docs/plans` to `docs/plans/completed`.** Move each finished plan from step 1 with `git mv`, keeping its file name. Don't delete plans. If the project keeps plans in another folder (`docs/superpowers/plans`, or the one its CLAUDE.md or AGENTS.md names), move them to a `completed/` folder inside it. Plans already in `completed/` stay where they are.
- **ADRs are reviewed, and the closed ones deleted.** Review the ADRs in `docs/adr/` (or the project's ADR folder) that this branch added or changed, and the older ADRs that the branch's work implements, rejects or overrides. Delete an ADR when it was implemented, denied (rejected, not accepted), or invalidated (superseded, or its context no longer holds after this branch). Keep an ADR that is still open: accepted but not yet implemented, or still under discussion. If `docs/adr/README.md` has an index, remove the rows of the deleted ADRs. If you can't tell an ADR's state from the code, the commits and the briefs, ask the user. Deleted ADRs stay reachable under `completed/<branch-name>`.
- **All other docs are in sync with the branch.** Check every doc that the branch's changes touch: `README.md`, `CLAUDE.md`, `AGENTS.md`, the docs in `docs/`, and any README of a changed package or plugin. Commands, flags, file paths, names, layouts and behaviour they describe must match the branch's code. Fix what is stale, add what is missing for new features, and remove what describes removed code. Use `grep` for the names the branch renamed or removed, so no reference stays behind. Don't rewrite docs the branch didn't affect.

## Preflight

Check everything before changing anything, so a problem stops the run with nothing half done. Work with `git -C <path>` and absolute paths throughout: the current session may live inside the worktree that gets removed at the end.

1. Find where each branch is checked out: `git worktree list --porcelain`.
   - The branch must be checked out somewhere, because steps 1-4 commit on it. If it isn't, ask whether to add a worktree for it.
   - The branch's worktree (if any) is what gets removed at the end. If the branch is checked out in the main repo root, there is no worktree to remove; the root must switch to another branch before the branch can be deleted, so ask the user what to switch to.
   - The target must be checked out somewhere to commit on it. If it isn't checked out anywhere, ask whether to check it out in the main repo root.
2. The branch must have no uncommitted changes to tracked files (`git -C <branch-wt> status --porcelain --untracked-files=no`). If it does, stop and ask: commit them, or leave them out?
3. The target's checkout must have no staged or modified tracked files, otherwise the squash would mix them into the commit. Untracked files there are fine.
4. `completed/<branch-name>` must not already exist. If it does, ask (overwrite, or pick another name).
5. Show what will land: `git log --oneline <target>..<branch>` and `git diff --stat <target>...<branch>`. If the log is empty there is nothing to merge; say so and ask whether to just archive and clean up.

## Steps

### 1. Find the finished plans and specs

Steps 1-3 apply when the project keeps plans and specs in the repository: `docs/plans`, `docs/superpowers/plans` and `docs/superpowers/specs` (from the superpowers skills), or the folders its CLAUDE.md or AGENTS.md names. If it has none, skip to step 4.

The finished plans and specs are the ones this branch added or changed, outside the `completed/` folders:

```bash
git -C <branch-wt> diff --name-status <target>...<branch> -- docs/plans docs/superpowers/plans docs/superpowers/specs ':!docs/plans/completed' ':!docs/superpowers/plans/completed'
```

Only these count. Plans and specs that were already on the target and that the branch didn't touch belong to other work; leave them alone. If the list is empty, skip to step 4.

### 2. Verify they were implemented

For each finished plan and spec, go through what it promises (tasks, steps, requirements, acceptance criteria) and check each item against the branch's code, tests and docs. A ticked checkbox isn't proof: confirm the code or test exists. A plan that names a file, function or test should find it in the branch.

For more than a couple of documents, check each one in a fresh subagent, so one long document doesn't crowd out the next. Give it the document path, the worktree path, the target and the instruction to report each item as done, partly done or not done, with evidence (file and line, commit, test name).

Collect the items that are partly done or not done. For each, work out why it wasn't done: deferred on purpose, blocked, out of scope, dropped as unnecessary, or simply not reached. Look in the commits, the briefs (`<branch-wt>/.handoffs/brief-*.md`, or the older `<branch-wt>/.claude/brief.md`), the plan's own notes and this session. If the reason can't be found, ask the user rather than guessing.

Show the user the list: what was done, what wasn't, and why. Items the user says were dropped on purpose and need no follow-up don't become backlog items, but name them in the final report.

### 3. Create backlog items for what wasn't done

Use the `backlog` skill to create one item in `docs/backlog/` per gap, or one per group of closely related gaps. If the project tracks follow-ups some other way (its CLAUDE.md names an issue tracker or a folder), use that. If neither is there, stop and ask the user where the gaps should go rather than inventing a format.

Each item has to stand on its own, because the plan it came from is about to be closed and its spec deleted. Someone picking it up months later should not need this session or the old plan. Include:

- what is missing, in enough detail to implement it
- the original plan or spec it came from: the plan's new path in `docs/plans/completed/`, or for a spec its path and `completed/<branch-name>` as the place to find it after deletion
- what the branch already did that this builds on: files, functions, tests
- what was learned during the work: findings, constraints, pitfalls, decisions
- why it wasn't done on this branch

Commit the backlog items on the branch, in its worktree.

### 4. Archive the branch

```bash
git branch completed/<branch-name> <branch>
```

This keeps the full pre-squash history reachable, including the specs and ADRs that the next step deletes and the backlog items from step 3. A full rename (`git branch -m`) fails while a worktree has the branch checked out, so copy the ref now and delete the original at the end.

### 5. Bring the docs in line

Apply the [Docs](#docs) rules in the branch's worktree, in this order:

1. Move the finished plans from step 1 into `docs/plans/completed/` (or the `completed/` folder of the project's plans folder). Delete the finished specs.
2. Review the ADRs and delete the implemented, denied and invalidated ones.
3. Bring README, CLAUDE.md, AGENTS.md and the other affected docs in sync with the branch.

If the branch only changed a plan, spec or ADR that was already on the target before it started, ask before moving or deleting it: it may still belong to other work.

Show the user the list: plans moved, specs deleted, ADRs deleted and kept (with the reason for each), and docs updated. Then commit on the branch. These commits land after the archive, so `completed/<branch-name>` still has the documents as they were.

### 6. Squash-merge into the target

```bash
git -C <target-wt> merge --squash <branch>
```

On conflicts, stop. Show the conflicted files and ask how to proceed: resolve them here, or abandon the squash and rebase the branch first. To abandon it, run `git -C <target-wt> reset --merge HEAD` (`merge --abort` doesn't work here: a squash merge leaves no `MERGE_HEAD`). The preflight made sure the target had no changes of its own, but check `git -C <target-wt> status` first in case anything changed since the conflict. Don't resolve conflicts on your own.

Then commit once. Write the message from the branch's commits and diff, in the repo's style (check `git log` on the target: prefix, tense, language). If the user gave a message, use theirs. Add any commit attribution lines the session requires.

### 7. Remove the worktree (if the branch has one)

```bash
git -C <main-repo> worktree remove <branch-wt>
```

Git refuses when the worktree has untracked files (ignored ones like `node_modules` or `.claude/` are fine). If it refuses, list those files and ask before using `--force`: they are not in any commit and will be gone.

Afterwards make sure the folder is really gone (`ls <branch-wt>`) and run `git worktree prune`. If a terminal or agent session still runs in that folder, tell the user it is now orphaned.

Never remove the main repo root.

### 8. Delete the branch

```bash
git branch -D <branch>
```

`-D` is needed because a squash merge doesn't make the branch an ancestor of the target. That's safe here: `completed/<branch-name>` holds everything except the docs commits from step 5, and those are in the squash commit. Deleting the branch also drops its `branch.<branch>.base` setting.

## Report

Finish with a short summary:

- the plans and specs checked, and how many of their items were done
- the backlog items created (paths), and items dropped on purpose with no backlog item
- `completed/<branch-name>` and the commit it points to
- the plans moved to `docs/plans/completed/` and the specs removed
- the ADRs deleted (implemented, denied or invalidated) and the ADRs kept
- the docs brought in sync (README, CLAUDE.md, AGENTS.md, others)
- the squash commit (hash + subject) and the target it landed on, and how the target was found
- the deleted branch, and the removed worktree path
- anything skipped or still pending, such as the target now being ahead of its remote

Don't push the target or the archive branch unless the user asks.
