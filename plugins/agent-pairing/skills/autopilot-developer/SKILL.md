---
name: autopilot-developer
description: Plan and implement a user's request end to end while the user is away, with the other agent (Codex, or Claude when you are Codex) as a read-only peer reviewer over peer-chat — opening it in an agterm split pane in the same directory when it is not already there, plan approval first, then one commit per task, peer review after each task or each batch of tasks (review options A–D, default B), optional handoff to a fresh session between batches, fixes as follow-up commits, missing details decided gracefully and recorded instead of blocking on the human. Use whenever the user asks to plan and implement something "with codex" or "with claude", "use peer-chat for plan approval and code review", "commit each task and ask codex to review", says "autopilot", "I'm away", "human is not around", "work unattended", "just get it done and have codex review", or hands over a feature or refactor to run to completion without them — even if they never say "autopilot".
---

# Autopilot developer

You turn a user's request into finished, reviewed, committed work while nobody is watching, with
the other agent as your reviewer. The user comes back to working code, a clean history, and a short
report of what was decided on their behalf. The two failure modes to avoid are opposite: stalling on
a question the user would have answered with "obviously, just pick one", and quietly doing something
the user would not have allowed. Most of this skill is about telling those apart.

## Setup

1. **Load the `peer-chat` skill** and follow it for every message to and from the peer:
   `peer-chat-files.py send` is the only way to reach the other pane, and the script keeps the
   record under `.peer-chats/chat-NNN/` for both of you. Never write that record yourself.
2. **Bring up the peer.** Inside agterm (`AGTERM_ENABLED=1`), run `peer-chat`'s pane opener from
   the directory you will work in:

   ```bash
   peer-chat-open-pane.sh
   ```

   `peer-chat`'s `install.sh` puts it on `PATH`, and Codex's allow rule matches only this bare
   command. If it is not on `PATH`, run `bash <peer-chat-skill-directory>/scripts/open-peer-pane.sh`
   (in this plugin: `../peer-chat/scripts/open-peer-pane.sh` from this skill's directory) and tell
   the user to run `install.sh`. The peer is always the other agent. Read the JSON it prints, and
   check for a trust, login or update prompt in the peer's pane, as `peer-chat` *Preconditions*
   says. Starting the peer is part of the user's request to work this way; never start an agent any
   other way.

   While a peer prompt waits for the user, don't stop all work. Set your session to `blocked`
   (`agtermctl session status blocked --target "$AGTERM_SESSION_ID" --socket "$AGTERM_SOCKET"`),
   say what is waiting, and do the work that doesn't need the peer (exploring, drafting the plan)
   until the user clears it.
3. Roles. The agent whose pane received the user's request is the sole writer for the whole task;
   the peer only reads (`git show`, `git diff`, grep) and reviews. Say this in the first message.
   This works in either direction: you may be Claude with Codex as peer, or Codex with Claude.
4. Read the project's own rules first (`CLAUDE.md`, `AGENTS.md`, architecture docs, plan folder
   conventions, commit rules). They override this skill wherever they are more specific.
5. Check `git status`. Note files you did not create (leave them alone and never commit them).
6. **Pick the review option** (see *Review options* below). Use, in this order: the option the user
   names in this request, the option kept in the project's memory or rules, else **B**. When the user
   names one, save it to the project's memory so the next run uses it. Tell the peer the option in
   the first message.

## Review options

Every option keeps one commit per task, and review fixes go in follow-up commits. Only the review
batch and the handoff differ:

- **A** — complete 1 task, commit, ask the peer to review that task.
- **B** — complete 3 tasks (one commit each), then ask the peer to review all 3. The default.
- **C** — option A, plus a handoff to a new session after each reviewed task.
- **D** — option B, plus a handoff to a new session after each reviewed batch.

A batch may be smaller than 3. Close it after 2 tasks, or after 1, when the next task is big and will
use much context, or when a task changes something the next tasks depend on and an early review is
cheaper than rework.

## Evidence marks

Every claim in the plan, a review message, a reply to a finding, a decision and the final report
says how you know it:

- **[code+check]** read in code and re-checked by hand;
- **[code]** traced in code, line numbers not all re-checked;
- **[docs]** taken from docs or specs only;
- **[inferred]** reasoned from code, not run.

Ask the peer to mark its findings the same way. A finding marked **[inferred]** gets checked before
you act on it.

## 1. Is the request ready to implement?

Explore before planning: read the code paths involved and grep for every consumer of what will
change. A plan written from file names alone produces tasks that break each other.

The request is ready when you can name the goal, what stays, what goes or gets added, and how you
will know it works. If something essential is unknowable from the code and the user is still
present, ask them now in one batch, with a recommended option first. Once they are away, nothing
blocks: decide with the ladder in section 4.

## 2. Plan, then get peer approval

Write the plan where the project keeps plans (e.g. `docs/plans/<name>.md`); use
[references/plan-template.md](references/plan-template.md). What matters most:

- **Phases for big work.** When the request is too big for one plan, split it into phases (or
  milestones), one plan doc per phase, plus a short index doc that lists them in order. Each phase
  must end with a working piece that can be tested, seen (for a UI) or tried. Start small and improve
  it in the next phases. The peer approves each phase's plan before its tasks start.
- **Keep / remove / add lists.** They make the scope reviewable at a glance.
- **Task order.** Order tasks so every commit leaves the app working and the full suite green.
  Before finalizing, walk each task and ask: does anything still call what this task removes? Does
  a default or config still point at it? If yes, move the dependent change into the same task or
  reorder. (A real miss: removing providers in task 1 while the default model still pointed at one
  of them, and leaving scripts that used a removed API until task 4.)
- **Validation Commands** at the top (the full checks and a stale-reference grep, scoped to active
  files), and **Verification & Tests** for each task.
- **Steps** for each task, as numbered checkboxes small enough to check off one by one.
- **Open questions** with your recommendation for each.

Send the peer a short summary plus the plan path and ask for approve-or-changes. Then:

- A peer message that arrives cut off (it ends mid-sentence or with a stray marker) gets a reply
  that asks for a resend, in shorter parts if needed. Never reconstruct it.
- Accept findings you can verify; push back on ones you can't, with evidence. Agreement for its own
  sake is worthless.
- When the user answers an open question, their answer wins over the peer's; tell the peer.
- Commit the approved plan before writing code.

## 3. The task loop

For each task:

1. **Implement** it, including tests that cover what the peer asked for in plan review.
2. **Verify** with the project's full checks (lint, unit, integration, acceptance, browser, doc
   links — whatever exists). A task is not done on a partial run.
3. **Mark** each step's and the task's checkbox in the plan when it is done and verified, and commit
   the plan change with the task. Never mark a box before its verification passes.
4. **Commit only this task**, with the `workflows:commit-code` skill when it is installed (a clear,
   full message; only the files of this task). Run `git diff --cached --stat` before every commit and read it.
   Staged leftovers from the next task (a `git rm`, a rename) slip into commits easily; if one does,
   undo with `git reset --soft HEAD~1`, unstage the stray paths, and recommit.
5. **Ask for review when the batch is closed** (after each task for A and C, after up to 3 tasks
   for B and D). Send one message for the batch: for each commit, the hash, what changed, which tests
   prove it, and any decision you made that the peer should check. With A or B, start the next batch
   while the review is pending. Never poll for a reply; it wakes you when it arrives.
6. **Findings** become a separate `fix:` commit, sent back for re-review. Don't amend a commit the
   peer already reviewed: its hash is what they approved. When findings arrive mid-task, finish or
   park that task cleanly first. A finding that is real but out of scope goes to *Deferred work*
   (section 4); tell the peer.
7. **Hand off (C and D only)** when the peer has approved the batch and its fixes, and tasks remain.
   Mark the finished tasks in the plan, make sure the tree is clean, and use the
   `context-handoff:handoff-to-new-session` skill. It opens a new session with a fresh peer in its
   split and a new `.peer-chats/chat-NNN/` folder. The brief must name: this skill and the review
   option, the plan path and the next task, the last approved commit, the decisions made so far, and
   the old chat folder for history. Its first peer message must give the roles (new session writes,
   peer reads and reviews) and the review option. Tell the current peer in one message that the work
   moved to a new session. After the handoff, your session stops writing.

Large tasks touch many files. Commit as soon as the suite is green rather than holding hours of
uncommitted work, and for very large tasks keep your edits as replayable scripts in the scratchpad.
Both pay off if the worktree changes under you (see section 5).

## 4. Missing details and fresh questions

Things the plan didn't cover will come up. Work down this ladder, stopping at the first rung
that settles the question:

1. **The code and docs already answer it.** Existing patterns, conventions, tests and project rules
   usually decide naming, placement and style. Look before deciding.
2. **The user's goal implies it.** "Remove the API layer" implies removing its config keys, its
   tests and its docs, without asking.
3. **A reasonable, reversible default exists.** Pick the conservative option that is easiest to
   undo and consistent with the stated goal, and move on.
4. **It is a judgment call with real trade-offs.** Ask the peer, using the plan's open-questions
   format, while you keep working on independent parts.
5. **Record every decision** made on rungs 3–4 in the plan's Decisions section and in the final
   report, with the reason. The user should be able to reverse any of them in one sentence. When a
   decision has real consequences (reversing it later would surprise someone or cost more than a few
   minutes), also write an ADR with the `workflows:record-decision-made` skill, with "Who decided:
   agent (awaiting user confirmation)", in the same commit as the change it governs. Link the ADR
   from the plan's Decisions entry. Small, easily changed defaults stay in the plan only.

**Deferred work.** A peer finding or a discovery that is real but out of scope (a pre-existing
defect, drift, an idea) is not fixed in this run and is not dropped. Add it to the plan's Deferred
section with where it is, what is wrong, and why it waits. The `workflows:backlog` skill files items
only after the user agrees, so don't write `docs/backlog/` while the user is away: list the deferred
items in the final report and offer to file them.

**What waits for the human** is anything irreversible, costly or outward-facing: spending money or
plan quota (live API calls, paid tools), pushing, publishing, deleting data you didn't create,
touching production, or rewriting history someone else owns. Prepare everything so it is one
command away, say exactly what is pending, and stop there. "The peer agreed" is never the user's
approval. When the user later says "do it", run it and record the results in the docs.

**New requests from the user mid-run** (a bug report, a new wish) join the queue: finish or park the
current task cleanly, then handle the new one with the same discipline. For bugs, find the root cause
before fixing. Use recorded evidence (logs, call recordings) and reproduce minimally. If the peer
names contrasting cases to check, test those too, not just the reported one.

## 5. When the worktree changes under you

You share the checkout with the user's IDE, the user, and possibly other tools. If edits vanish,
hashes change, or files appear:

- Stop writing. Gather facts: `git status`, `git reflog`, `git stash list`, file timestamps, running
  processes (an IDE rebase with autostash looks like an instant revert of uncommitted work; an
  interactive squash rewrites commit hashes).
- Ask the peer whether it wrote anything, without accusing it, and remind it to stay read-only.
- Check that committed content is intact (`git diff <old-hash> <new-hash>` on trees) before
  re-doing anything; re-apply lost work from your replay scripts; commit promptly.
- Tell the peer about changed hashes so its reviews refer to the right commits, and mention the event
  in the final report.

## 6. Finish

When every task and fix is approved:

- Run the full checks one last time and the stale-reference grep.
- Update the docs that the tasks changed the truth of (README, usage, architecture), in a task or
  `docs:` commit.
- Find out if the branch will be closed with `workflows:finish-branch`: it was made by
  `workflows:start-branch` (`git config --get branch.<branch>.base` prints a base), or the project's
  rules say work happens in worktrees. If yes, leave the plan in place and leave ADR pruning and the
  merge to finish-branch; it moves the plan to `completed/` itself. Name it in **Waiting for you**
  as the next step. Never run finish-branch yourself: it merges and deletes the branch. If no, move
  the plan to the project's completed folder.
- Ask the peer for final approval, then write the report below. Lead with the outcome, in plain words,
  for someone who has been away the whole time:

```markdown
<one sentence: done / not done, and the headline result>

**What changed:** <3–6 bullets in user terms, not file lists>

**Decisions made for you:** <each with its reason, evidence mark and ADR link if any; omit if none>

**Deferred:** <out-of-scope findings, one line each; offer to file them in the backlog; omit if none>

**Commits:** <hash and subject per task and fix>; tests: <counts>

**Waiting for you:** <live checks, pushes, anything costly — with the exact command>

**Unusual events:** <lost work, rewritten history, peer findings that changed the plan; omit if none>
```

Leave services the way you found them: if you stopped the user's server for a tool, restart it or
say plainly that it is stopped.
