# workflows

Git and development workflow skills.

- `start-branch` - start work in its own branch and sibling worktree, and open a new session there
- `finish-branch` - check the plans were done, archive the branch, move plans to `docs/plans/completed`, prune ADRs, sync docs, squash-merge it into its base, remove the worktree
- `commit-code` - commit the changes of the current feature with a full message
- `backlog` - file, dedupe, update and close items in `docs/backlog/`
- `record-decision-made` - record a decision as an ADR in `docs/adr/`
- `doc-review` - review docs like code and report issues by severity

`start-branch` opens the new session in agterm and follows the briefs of `handoff-to-new-session` and the
folders of `peer-chat`; install the `context-handoff` and `agent-pairing` plugins too.

## Install

```
/plugin marketplace add <repo>
/plugin install workflows@ahalilov
```

Codex has no plugins: link a skill for it with `<repo>/link-one-codex.sh plugins/workflows/skills/<skill>`.

Check: `claude plugin validate plugins/workflows` and
`claude --plugin-dir plugins/workflows plugin details workflows`.
