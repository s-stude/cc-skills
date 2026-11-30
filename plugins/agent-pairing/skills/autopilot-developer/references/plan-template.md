# Plan template

Copy into the project's plan folder and fill in. Keep it short enough that the peer can review it in
one read; detail belongs in the tasks, not in prose. For work split into phases, use one copy per
phase; each phase ends with a working piece that can be tested, seen or tried.

The header and the tasks follow the user's plan format; the sections around them give the peer the
scope to review and keep the record of the run. Check each step's box, then the task's box, only
when it is done and verified.

```markdown
# Plan: <title>

Status: draft, awaiting peer review. Updated: <date>.

## Validation Commands

- `<full check commands: lint, unit, integration, e2e — whatever exists>`
- `<stale-reference grep, scoped to active files>` — allowed exceptions: <list>
- Live or costly checks, only with the user's approval: `<command>`

## Goal

<what the user asked for, in one paragraph; quote their words where they are precise>

## Keep

- <components, APIs, behaviour that must survive unchanged>

## Remove / Add

- <what goes away or is new, concrete: files, config keys, endpoints, scripts, docs>

## Design

<only the decisions that are not obvious from the lists above: new interfaces, data or API shape
changes, migration of existing user state, error codes, security constraints>

## Tasks

One task = one commit; each commit keeps the app usable and the full suite green. Review option:
<A | B | C | D> — the peer reviews after each task (A, C) or each batch of up to 3 tasks (B, D).

### [ ] Task 1: <name>

#### Steps:

1. [ ] <change, with the file>
2. [ ] <tests that prove it>

#### Verification & Tests

- `<commands for this task>`

### [ ] Task 2: <name>

#### Steps:

1. [ ] …

#### Verification & Tests

- `…`

## Decisions

<filled during the run: question, decision, reason with evidence mark, who decided (user / peer / default), ADR link if one was written>

## Deferred

<filled during the run: real but out-of-scope findings — where, what is wrong, why it waits>

## Open questions for review

1. <question> — recommended: <option>, because <reason> <evidence mark>.
```

Before sending it for review, walk the task list once more: for each task, list what it removes or
renames and grep for the remaining callers. A caller that survives into a later task means the two
changes belong in the same commit or the order is wrong.
