# agent-pairing

Claude Code and Codex work as peers in the two panes of an agterm split.

The peer is always the other agent: Claude opens and talks to Codex, Codex opens and talks to Claude.

- `peer-chat` - the two agents talk through message files in `.peer-chats/chat-NNN/`
- `autopilot-developer` - plan and implement a request unattended, one commit per task, with the other agent
  reviewing over peer-chat

Both need the agterm terminal. `autopilot-developer` needs `peer-chat`.

## Install

Claude Code:

```
/plugin marketplace add <repo>
/plugin install agent-pairing@ahalilov
```

Then run `skills/peer-chat/install.sh` once. It puts the peer-chat commands on `PATH`, links the skill for
Codex and adds the Codex allow rules. Codex has no plugins: link `autopilot-developer` for it with
`<repo>/link-one-codex.sh plugins/agent-pairing/skills/autopilot-developer`.

`skills/peer-chat/scripts/open-peer-pane.sh` and `skills/autopilot-developer/scripts/open-peer-pane.sh` are
the same file; keep them identical.
