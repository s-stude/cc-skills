# session-analysis

Analyze past Claude Code sessions: tokens, cost, tool calls and time, transcript analysis, and saving what a session learned into CLAUDE.md.

- `token-analysis` - audit tokens, cost, tool calls and time across past sessions of a project, branch or worktree
- `cc-session-jsonl-analysis` - analyze session transcripts (.jsonl) under ~/.claude/projects/
- `learn-from-session` - save what this session learned into CLAUDE.md or CLAUDE.local.md

## Install

```
/plugin marketplace add <repo>
/plugin install session-analysis@ahalilov
```

Codex has no plugins: link a skill for it with `<repo>/link-one-codex.sh plugins/session-analysis/skills/<skill>`.
