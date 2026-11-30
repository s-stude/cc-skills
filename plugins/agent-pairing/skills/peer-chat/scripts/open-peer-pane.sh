#!/usr/bin/env bash
# Make sure the other agent runs in the split pane of this agterm session, in this directory.
# The peer is always the other agent: Claude in this pane -> Codex in the other, Codex -> Claude. A
# --peer that names your own agent is refused. Checks first: reuses a running peer (and shows
# its pane if hidden), opens or shows the split when the pane is free, and never touches a pane that runs
# something else.
# autopilot-developer uses this script too, through peer-chat-open-pane.sh on PATH; there is no other copy.
#
# Usage: open-peer-pane.sh [--peer codex|claude] [--wait SECONDS]
# Prints one JSON line: {"status": "...", "peer": "...", "pane": "left|right", "cwd": "...", ...}
#   status: already-running | started | not-in-agterm | same-agent | pane-busy | no-launch | start-timeout
# Exit 0 for already-running and started, 1 otherwise.

set -euo pipefail

peer=""
wait_s=60
while [ $# -gt 0 ]; do
  case "$1" in
    --peer) peer="$2"; shift 2 ;;
    --wait) wait_s="$2"; shift 2 ;;
    *) echo "unknown argument: $1" >&2; exit 2 ;;
  esac
done
case "$peer" in ""|codex|claude) ;; *) echo "--peer must be codex or claude" >&2; exit 2 ;; esac

say() { printf '%s\n' "$1"; }

if [ "${AGTERM_ENABLED:-}" != "1" ] || [ -z "${AGTERM_SESSION_ID:-}" ] || [ -z "${AGTERM_SOCKET:-}" ]; then
  say '{"status":"not-in-agterm"}'; exit 1
fi

ctl() { agtermctl "$@" --socket "$AGTERM_SOCKET"; }
cwd="$(pwd -P)"

# Facts about this session: which pane is mine, what each pane runs.
facts() {
  ctl tree --json | python3 -c '
import json, os, re, sys
tree = json.load(sys.stdin)
sid, me = os.environ["AGTERM_SESSION_ID"].lower(), os.environ.get("AGTERM_PANE_ID", "").lower()
def find(node):
    if isinstance(node, dict):
        if str(node.get("id", "")).lower() == sid and "surfaces" in node:
            return node
        node = list(node.values())
    if isinstance(node, list):
        for child in node:
            hit = find(child)
            if hit:
                return hit
s = find(tree) or {}
mine = next((x["kind"] for x in s.get("surfaces", []) if str(x.get("paneID", "")).lower() == me), os.environ.get("AGTERM_PANE", "left"))
other = "right" if mine == "left" else "left"
argv = lambda k: [str(p) for p in (s.get("foreground" if k == "left" else "splitForeground") or [])]
fg = lambda k: " ".join(argv(k)).replace("\n", " ").replace("\x1f", " ")
def agent(k):
    # Only the program itself counts, or the script right after an interpreter (node .../codex).
    parts = argv(k)
    if not parts:
        return ""
    name = os.path.basename(parts[0])
    if re.fullmatch(r"node|bun|deno|python[0-9.]*|ruby|perl|sh|bash|zsh", name):
        name = os.path.basename(parts[1]) if len(parts) > 1 and not parts[1].startswith("-") else ""
    name = os.path.splitext(name)[0]
    return name if name in ("claude", "codex") else ""
shell = lambda k: s.get(("foregroundShell" if k == "left" else "splitForegroundShell")) or ""
other_id = next((x.get("paneID", "") for x in s.get("surfaces", []) if x.get("kind") == other), "")
print("\x1f".join([mine, other, "1" if s.get("hasSplit") else "0", agent(mine), agent(other), fg(other), shell(other), other_id, s.get("splitCwd") or s.get("cwd") or ""]))
'
}
refresh() {
  IFS=$'\x1f' read -r mine other has_split my_agent other_agent other_fg other_shell other_id split_cwd < <(facts)
}
show_split() { ctl session split on --target "$AGTERM_SESSION_ID" >/dev/null; }

refresh

# When the pane's command line does not tell, use the marker each agent sets in its shells.
if [ -z "$my_agent" ]; then
  if [ -n "${CLAUDECODE:-}" ] && [ -z "${CODEX_THREAD_ID:-}" ]; then my_agent=claude
  elif [ -n "${CODEX_THREAD_ID:-}" ] && [ -z "${CLAUDECODE:-}" ]; then my_agent=codex
  fi
fi
if [ -n "$peer" ] && [ "$peer" = "$my_agent" ]; then
  say "{\"status\":\"same-agent\",\"reason\":\"you are $my_agent; the peer must be the other agent (claude -> codex, codex -> claude)\"}"; exit 1
fi
if [ -z "$peer" ]; then
  case "$my_agent" in
    claude) peer=codex ;;
    codex) peer=claude ;;
    *) say '{"status":"no-launch","reason":"cannot tell which agent runs in this pane; pass --peer with the other agent (claude -> codex, codex -> claude)"}'; exit 1 ;;
  esac
fi

busy() { say "{\"status\":\"pane-busy\",\"peer\":\"$peer\",\"pane\":\"$other\",\"running\":\"${other_fg//\"/}\"}"; exit 1; }

# Check before touching anything: a running peer is reused, any other program is left alone.
if [ "$has_split" = "1" ]; then
  case "$other_agent" in
    "$peer") show_split; say "{\"status\":\"already-running\",\"peer\":\"$peer\",\"pane\":\"$other\",\"cwd\":\"$split_cwd\"}"; exit 0 ;;
  esac
  [ -z "$other_fg" ] || busy
fi

# The split is absent, or hidden with no program in it (its shell may not be realized yet): show it and
# wait for its shell.
show_split
for _ in $(seq 1 20); do
  refresh
  { [ -n "$other_shell" ] || [ -n "$other_fg" ]; } && break
  sleep 0.5
done
case "$other_agent" in
  "$peer") say "{\"status\":\"already-running\",\"peer\":\"$peer\",\"pane\":\"$other\",\"cwd\":\"$split_cwd\"}"; exit 0 ;;
esac
[ -z "$other_fg" ] || busy
[ -n "$other_shell" ] || { say '{"status":"no-launch","reason":"split shell did not start"}'; exit 1; }

# The launch line runs in the user's interactive shell, so their own codex/claude wrappers apply.
launch=$peer
# A long Codex status line wraps in a split pane, and the send guard then refuses the prompt above it
# (peer-chat-typing.py, CODEX_FOOTER_RE). Keep it short for the peer only; the user's config stays as it is.
[ "$peer" = codex ] && launch="codex -c $(printf '%q' 'tui.status_line=["model-with-reasoning","context-used"]')"
line="cd $(printf '%q' "$cwd") && $launch"
if [ "$(ctl restore mode 2>/dev/null | sed -n 's/^this launch: .*active \([a-z]*\).*/\1/p')" = "live" ] && [ -n "$other_id" ]; then
  ctl session restart --target "$AGTERM_SESSION_ID" --pane-id "$other_id" --command "$line" >/dev/null
else
  # A fresh split shell at its prompt is the one place a typed launch line is safe.
  ctl session type --target "$AGTERM_SESSION_ID" --pane "$other" "$line"$'\n' >/dev/null
fi

deadline=$(( $(date +%s) + wait_s ))
while [ "$(date +%s)" -lt "$deadline" ]; do
  refresh
  case "$other_agent" in
    "$peer") say "{\"status\":\"started\",\"peer\":\"$peer\",\"pane\":\"$other\",\"cwd\":\"$cwd\"}"; exit 0 ;;
  esac
  sleep 1
done
say "{\"status\":\"start-timeout\",\"peer\":\"$peer\",\"pane\":\"$other\"}"; exit 1
