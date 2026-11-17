# workflows

Claude Code plugin with git and development workflow skills. Published through the `akha-workflows`
marketplace in this folder.

## Skills

- `start-branch` - start work in its own branch and sibling worktree, and open a new session there
- `finish-branch` - check the plans were done, archive the branch, squash-merge it into its base, remove the worktree
- `commit-code` - commit the changes of the current feature with a full message
- `backlog` - file, dedupe, update and close items in `docs/backlog/`
- `record-decision-made` - record a decision as an ADR in `docs/adr/`
- `doc-review` - review docs like code and report issues by severity
- `autopilot-developer` - plan and implement a request unattended, with Codex or Claude reviewing over peer-chat

`autopilot-developer` needs the agterm terminal and the `peer-chat` skill.

## Layout

The skill folders sit at this folder's root, not under `skills/`, so the repo's `link-one-cc.sh` and
`link-one-codex.sh` keep working. `.claude-plugin/plugin.json` lists them in its `skills` field.

## Install

```
/plugin marketplace add <path-to-this-folder>
/plugin install workflows@akha-workflows
```

Check: `claude plugin validate .` and `claude --plugin-dir . plugin details workflows`.
