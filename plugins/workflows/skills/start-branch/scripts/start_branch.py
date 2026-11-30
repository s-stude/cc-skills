#!/usr/bin/env python3
"""Create a branch worktree next to the main checkout and open a Claude session in it.

  start_branch.py --name <name> [--base <branch>]     new branch <base>-worktree-<name>
  start_branch.py --branch <branch> [--base <branch>] existing branch (local, or on one remote)
  --check        run the checks and print the plan; create nothing
  --brief FILE   use FILE as .handoffs/brief-000.md (task mode); without it a no-task brief is written

Prints one JSON object. Exit 0 for "checked", "started" and "created"; 1 for "blocked" and "need-base"; 2 for usage errors.
"""
import argparse
import json
import os
import shutil
import subprocess
import sys
import time
from pathlib import Path

parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
target = parser.add_mutually_exclusive_group(required=True)
target.add_argument("--name")
target.add_argument("--branch")
parser.add_argument("--base")
parser.add_argument("--brief", type=Path)
parser.add_argument("--check", action="store_true")
parser.add_argument("--wait", type=float, default=30)
args = parser.parse_args()


def git(*command, cwd=None, check=False):
	result = subprocess.run([ "git", *command ], cwd=cwd, capture_output=True, text=True)
	if check and result.returncode:
		raise RuntimeError(f"git {' '.join(command)}: {result.stderr.strip() or result.stdout.strip()}")
	return result.stdout.strip() if not result.returncode else None


def done(status, code, **fields):
	print(json.dumps({ "status": status, **fields }, indent=2))
	sys.exit(code)


def blocked(*reasons, **fields):
	done("blocked", 1, reasons=list(reasons), **fields)


def local_branch(name):
	return git("rev-parse", "--verify", "--quiet", f"refs/heads/{name}") is not None


def remote_refs(name):
	refs = (git("for-each-ref", "--format=%(refname:short)", "refs/remotes") or "").splitlines()
	return [ ref for ref in refs if "/" in ref and ref.split("/", 1)[1] == name ]


def worktrees():
	entries, entry = [], {}
	for line in (git("worktree", "list", "--porcelain") or "").splitlines() + [ "" ]:
		if not line:
			if entry:
				entries.append(entry)
			entry = {}
			continue
		key, _, value = line.partition(" ")
		entry[key] = value or True
	return entries


if git("rev-parse", "--is-inside-work-tree") != "true":
	blocked("not inside a git work tree")
common = Path(git("rev-parse", "--path-format=absolute", "--git-common-dir"))
main_root = common.parent
if (git("rev-parse", "--is-bare-repository") != "false" or common.name != ".git"
		or git("-C", str(main_root), "rev-parse", "--path-format=absolute", "--git-common-dir") != str(common)):
	blocked("unusual repository layout (bare, separate git dir or submodule): ask the user for the project name and the worktree folder")
project, parent = main_root.name, main_root.parent

notes = []
if args.name:
	if "/" in args.name or not args.name.strip():
		done("usage", 2, reasons=[ f"--name must be one path segment: {args.name!r}" ])
	base = args.base or git("branch", "--show-current")
	if not base:
		blocked("detached HEAD: ask the user which branch to start from")
	if not local_branch(base):
		blocked(f"base branch {base} does not exist locally")
	name, branch, existing = args.name, f"{base}-worktree-{args.name}", False
else:
	branch, existing = args.branch, True
	name = branch.rsplit("-worktree-", 1)[1] if "-worktree-" in branch else branch.replace("/", "-")
	base = args.base or git("config", "--get", f"branch.{branch}.base")
	if not base and local_branch(branch):
		created = ((git("reflog", "show", "--format=%gs", branch) or "").splitlines() or [ "" ])[-1]
		guess = created.removeprefix("branch: Created from ") if created.startswith("branch: Created from ") else ""
		if guess and guess != branch and local_branch(guess):
			base = guess
	if not base:
		notes.append("base unknown: the real run needs --base")

if git("check-ref-format", "--branch", branch) is None:
	done("usage", 2, reasons=[ f"not a valid branch name: {branch}" ])
wt = parent / f"{project}-worktree-{name}"

reasons, details = [], {}
remotes = remote_refs(branch)
if existing:
	if not local_branch(branch):
		if not remotes:
			reasons.append(f"branch {branch} does not exist locally or on a remote")
		elif len(remotes) > 1:
			reasons.append(f"branch {branch} is on more than one remote: {', '.join(remotes)}")
	for entry in worktrees():
		if entry.get("branch") == f"refs/heads/{branch}":
			reasons.append(f"branch {branch} is already checked out in {entry['worktree']}")
else:
	if local_branch(branch):
		reasons.append(f"branch {branch} already exists locally")
		details["branchLastCommit"] = git("log", "-1", "--oneline", branch)
		details["branchAheadOfBase"] = git("rev-list", "--count", f"{base}..{branch}")
	if remotes:
		reasons.append(f"branch {branch} already exists on a remote: {', '.join(remotes)}")
if wt.exists():
	listed = next((entry for entry in worktrees() if entry.get("worktree") == str(wt)), None)
	reasons.append(f"folder {wt} exists" + (f" (a worktree on {listed.get('branch', 'detached HEAD')})" if listed else " (not a registered worktree)"))
elif any(entry.get("worktree") == str(wt) for entry in worktrees()):
	reasons.append(f"a worktree is registered at {wt} but its folder is gone: `git worktree prune` would clear it")
if args.brief and not args.brief.is_file():
	reasons.append(f"brief file not found: {args.brief}")

plan = { "branch": branch, "base": base, "worktree": str(wt), "name": name, "existingBranch": existing }
if not existing and git("status", "--porcelain", "--untracked-files=no"):
	notes.append("the current checkout has uncommitted changes; they are not in the new worktree")
if reasons:
	blocked(*reasons, **plan, **details, notes=notes)
if args.check:
	done("checked", 0, **plan, notes=notes)
if not base:
	done("need-base", 1, reasons=[ f"base of {branch} is unknown (no --base, no branch.{branch}.base, no reflog creation entry): ask the user, then rerun with --base" ], **plan)

if existing:
	add = [ "worktree", "add", str(wt), branch ] if local_branch(branch) else [ "worktree", "add", "--track", "-b", branch, str(wt), remotes[0] ]
else:
	add = [ "worktree", "add", str(wt), "-b", branch, base ]
try:
	git(*add, check=True)
	git("config", f"branch.{branch}.base", base, check=True)
except RuntimeError as error:
	blocked(str(error), **plan)

exclude = Path(git("-C", str(wt), "rev-parse", "--git-path", "info/exclude"))
exclude = exclude if exclude.is_absolute() else wt / exclude
exclude.parent.mkdir(parents=True, exist_ok=True)
for folder in (".handoffs", ".peer-chats"):
	if git("-C", str(wt), "check-ignore", "-q", f"{folder}/x") is None:
		with exclude.open("a") as stream:
			stream.write(f"{folder}/\n")

brief = wt / ".handoffs" / "brief-000.md"
brief.parent.mkdir(exist_ok=True)
if args.brief:
	shutil.copyfile(args.brief, brief)
else:
	brief.write_text(f"""# Brief 000: {branch}

- Worktree: {wt}
- Branch: {branch}
- Base: {base}
- Task: none given. The user opened this worktree only to work on the branch.

Don't read, explore, review or set up anything yet. Reply with one line: the branch name and that you are
ready. Then wait for the user's instructions.

When the work is done, the finish-branch skill lands the branch on its base.
""")
plan["brief"] = str(brief)

if not (os.environ.get("AGTERM_SOCKET") and os.environ.get("AGTERM_SESSION_ID")):
	done("created", 0, **plan, notes=notes, command=f"cd {wt} && HANDOFF_SEQ=000 claude \"$(cat .handoffs/brief-000.md)\"")

socket, own_id = os.environ["AGTERM_SOCKET"], os.environ["AGTERM_SESSION_ID"]


def ctl(*command):
	result = subprocess.run([ "agtermctl", *command, "--socket", socket ], capture_output=True, text=True)
	if result.returncode:
		raise RuntimeError(f"agtermctl {' '.join(command)}: {result.stderr.strip() or result.stdout.strip()}")
	return result.stdout.strip()


def find(session_id):
	found = []

	def walk(node):
		if isinstance(node, dict):
			if str(node.get("id", "")).lower() == session_id.lower() and ("realized" in node or "foreground" in node):
				found.append(node)
			for value in node.values():
				walk(value)
		elif isinstance(node, list):
			for value in node:
				walk(value)

	tree = json.loads(ctl("tree", "--json"))
	walk(tree.get("result", tree))
	return found[0] if found else None


# zsh -ic loads .zshrc, so the user's own claude function or alias applies; exec zsh -l keeps the session open
command = "zsh -ic 'export HANDOFF_SEQ=000; claude \"$(cat .handoffs/brief-000.md)\"; exec zsh -l'"
try:
	new_id = ctl("session", "new", "--after", own_id, "--no-select", "--cwd", str(wt), "--name", name, "--command", command).splitlines()[-1].strip()
except RuntimeError as error:
	blocked(f"worktree created, session not opened: {error}", **plan, notes=notes)
subprocess.run([ "agtermctl", "session", "info", branch, "--target", new_id, "--socket", socket ], capture_output=True)

running, deadline = False, time.monotonic() + args.wait
while time.monotonic() < deadline:
	running = "claude" in " ".join((find(new_id) or {}).get("foreground") or [])
	if running:
		break
	time.sleep(0.5)
if not running:
	notes.append(f"claude was not seen in the new session within {args.wait:g}s: look at the session")
done("started", 0, **plan, session=new_id, claudeRunning=running, notes=notes)
