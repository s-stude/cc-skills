# Skills

Claude Code agent skills I've built or collected across different projects. Most are published as plugins in
the `ahalilov` marketplace; the rest are installed by link.

## Layout

```
.claude-plugin/marketplace.json   the ahalilov marketplace: lists every plugin in plugins/
plugins/<plugin>/                 one plugin: .claude-plugin/plugin.json, README.md, skills/<skill>/SKILL.md
third-party/                      copies of other people's skills, not published
_project-related/, _roadmap/      project-specific skills, not published
link-*.sh, unlink-*.sh            link skills into ~/.claude/skills or ~/.codex/skills
```

## Install for Claude Code

```
/plugin marketplace add <path-to-this-repo>
/plugin install workflows@ahalilov
/plugin install agent-pairing@ahalilov
```

Install the plugins you want the same way. `claude plugin validate plugins/<plugin>` checks one plugin, and
`claude plugin validate .claude-plugin/marketplace.json` checks the marketplace.

Skills outside `plugins/` are linked instead:

```sh
./link-all-cc.sh                                     # every skill outside plugins/
./link-one-cc.sh third-party/telegram-mcp-setup/     # one skill: ~/.claude/skills/telegram-mcp-setup
./unlink-one-cc.sh third-party/telegram-mcp-setup/
```

## Install for Codex

Codex has no plugins, so every skill is linked into `${CODEX_HOME:-~/.codex}/skills`:

```sh
./link-all-codex.sh                                         # every skill, plugins/ included
./link-one-codex.sh plugins/workflows/skills/start-branch/  # one skill
```

`*-all-*` finds every folder with a `SKILL.md` at any depth and runs the matching `*-one-*` on it. The `-cc`
scripts skip `plugins/`, so Claude Code does not load a plugin skill twice. All of them skip a skill whose
`name:` differs from its folder name or repeats another skill's folder name, since those would clash. They run
from any directory and are safe to re-run. They only touch their own links: a real directory, or a symlink to
somewhere else, is reported and left alone.

[peer-chat](plugins/agent-pairing/skills/peer-chat) also needs its own `install.sh`: it links the skill for
Codex, puts three commands on `PATH` and adds the Codex rules.

## Plugins

### workflows

| Skill | What it does |
|---|---|
| [start-branch](plugins/workflows/skills/start-branch) | Starts work in a new branch and sibling worktree, writes a brief, opens a Claude session there |
| [finish-branch](plugins/workflows/skills/finish-branch) | Checks plans were implemented, backlogs leftovers, moves plans to `docs/plans/completed`, prunes ADRs, syncs docs, squash-merges and archives the branch |
| [commit-code](plugins/workflows/skills/commit-code) | Commits the changes for a feature with a clear message |
| [backlog](plugins/workflows/skills/backlog) | Files, dedupes and closes deferred work items in `docs/backlog/` |
| [record-decision-made](plugins/workflows/skills/record-decision-made) | Records a decision as an ADR in `docs/adr/` |
| [doc-review](plugins/workflows/skills/doc-review) | Reviews docs like code: gaps, conflicts, broken links, stale references |

### agent-pairing

| Skill | What it does |
|---|---|
| [peer-chat](plugins/agent-pairing/skills/peer-chat) | Lets Claude Code and Codex talk as peers in an agterm split through message files, and opens the peer in the split |
| [autopilot-developer](plugins/agent-pairing/skills/autopilot-developer) | Plans and implements a request unattended, one commit per task, with the other agent reviewing over peer-chat |

### context-handoff

| Skill | What it does |
|---|---|
| [handoff-to-new-session](plugins/context-handoff/skills/handoff-to-new-session) | Hands work off to a fresh session through a written brief; a hook prompts it at 80% context |

### learn-repo

| Skill | What it does |
|---|---|
| [learn-repo](plugins/learn-repo/skills/learn-repo) | Turns codebase findings into interactive HTML learning pages |
| [c4-model](plugins/learn-repo/skills/c4-model), [data-flow](plugins/learn-repo/skills/data-flow), [data-model](plugins/learn-repo/skills/data-model), [flow-diagram](plugins/learn-repo/skills/flow-diagram), [module-dependency](plugins/learn-repo/skills/module-dependency) | One view each: C4 levels, data flow, entities, swimlanes, module imports |

### session-analysis

| Skill | What it does |
|---|---|
| [token-analysis](plugins/session-analysis/skills/token-analysis) | Reports tokens, cost, tool calls and time spent across past Claude Code sessions |
| [cc-session-jsonl-analysis](plugins/session-analysis/skills/cc-session-jsonl-analysis) | Analyzes session transcripts (`.jsonl`) under `~/.claude/projects/` |
| [learn-from-session](plugins/session-analysis/skills/learn-from-session) | Saves what a session learned into `CLAUDE.md` |

### coding-guides

| Skill | What it does |
|---|---|
| [nodejs-architecture](plugins/coding-guides/skills/nodejs-architecture) | Guide to modular, plug-and-play Node.js backends |
| [software-engineering-logging-guidelines](plugins/coding-guides/skills/software-engineering-logging-guidelines) | When and how to add logging to code |

### dev-tools

| Skill | What it does |
|---|---|
| [find-docs](plugins/dev-tools/skills/find-docs) | Looks up library and framework documentation |
| [serve-static](plugins/dev-tools/skills/serve-static) | Serves static files locally with `npx serve` and an `npm start` script |

## Not published

| Skill | What it does |
|---|---|
| [telegram-mcp-setup](third-party/telegram-mcp-setup) | Wizard for connecting Telegram to Claude Code via telegram-mcp |
| [petroleum-jobs](_project-related/petroleum-jobs) | Rigzone pipeline: collect job URLs, save each post as markdown, normalize it to JSON (several skills) |
| [airport-jobs](_project-related/airport-jobs/skills) | Turn a job URL or text into JSON, then assign it a category (several skills) |
| [roadmap start/finish-branch](_roadmap) | Versions of start-branch and finish-branch for the roadmap project |

## Credits

[peer-chat](plugins/agent-pairing/skills/peer-chat) started from someone else's recipe and has since been rewritten; [telegram-mcp-setup](third-party/telegram-mcp-setup) is a copy of someone else's work. Their READMEs link the originals.
