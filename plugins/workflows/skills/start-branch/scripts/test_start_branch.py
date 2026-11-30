import json
import os
import subprocess
import tempfile
import unittest
from pathlib import Path

SCRIPT = Path(__file__).with_name("start_branch.py")
ENV = { key: value for key, value in os.environ.items() if not key.startswith("AGTERM_") }


def git(cwd, *command):
	subprocess.run([ "git", *command ], cwd=cwd, check=True, capture_output=True)


def run(cwd, *command):
	result = subprocess.run([ "python3", str(SCRIPT), *command ], cwd=cwd, env=ENV, capture_output=True, text=True)
	return result.returncode, json.loads(result.stdout)


class StartBranchTest(unittest.TestCase):
	def setUp(self):
		self.tmp = tempfile.TemporaryDirectory()
		self.parent = Path(self.tmp.name).resolve()
		self.repo = self.parent / "shop"
		self.repo.mkdir()
		git(self.repo, "init", "-q", "-b", "main")
		git(self.repo, "-c", "user.name=t", "-c", "user.email=t@t", "commit", "-q", "--allow-empty", "-m", "init")

	def tearDown(self):
		self.tmp.cleanup()

	def test_check_creates_nothing(self):
		code, out = run(self.repo, "--name", "login", "--check")
		self.assertEqual((code, out["status"]), (0, "checked"))
		self.assertEqual(out["branch"], "main-worktree-login")
		self.assertFalse((self.parent / "shop-worktree-login").exists())

	def test_new_branch_without_task(self):
		code, out = run(self.repo, "--name", "login")
		self.assertEqual((code, out["status"]), (0, "created"))
		wt = self.parent / "shop-worktree-login"
		brief = (wt / ".handoffs" / "brief-000.md").read_text()
		self.assertIn("Task: none given", brief)
		base = subprocess.run([ "git", "config", "--get", "branch.main-worktree-login.base" ], cwd=self.repo, capture_output=True, text=True).stdout.strip()
		self.assertEqual(base, "main")
		ignored = subprocess.run([ "git", "check-ignore", "-q", ".peer-chats/x" ], cwd=wt).returncode
		self.assertEqual(ignored, 0)

	def test_task_brief_is_copied(self):
		task = self.parent / "task.md"
		task.write_text("# Do the thing\n")
		run(self.repo, "--name", "thing", "--brief", str(task))
		self.assertEqual((self.parent / "shop-worktree-thing" / ".handoffs" / "brief-000.md").read_text(), "# Do the thing\n")

	def test_existing_name_is_blocked(self):
		run(self.repo, "--name", "login")
		code, out = run(self.repo, "--name", "login")
		self.assertEqual((code, out["status"]), (1, "blocked"))
		self.assertTrue(any("already exists" in reason for reason in out["reasons"]))

	def test_existing_branch_gets_worktree_and_base_from_reflog(self):
		git(self.repo, "branch", "main-worktree-retry")
		code, out = run(self.repo, "--branch", "main-worktree-retry")
		self.assertEqual((code, out["status"]), (0, "created"))
		self.assertEqual(out["base"], "main")
		self.assertTrue((self.parent / "shop-worktree-retry").is_dir())

	def test_unknown_base_asks(self):
		git(self.repo, "branch", "orphan-ish")
		git(self.repo, "reflog", "expire", "--expire=now", "--all")
		code, out = run(self.repo, "--branch", "orphan-ish")
		self.assertEqual((code, out["status"]), (1, "need-base"))
		self.assertFalse((self.parent / "shop-worktree-orphan-ish").exists())
		code, out = run(self.repo, "--branch", "orphan-ish", "--base", "main")
		self.assertEqual((code, out["status"], out["base"]), (0, "created", "main"))

	def test_branch_checked_out_elsewhere_is_blocked(self):
		code, out = run(self.repo, "--branch", "main")
		self.assertEqual(code, 1)
		self.assertTrue(any("already checked out" in reason for reason in out["reasons"]))

	def test_missing_branch_is_blocked(self):
		code, out = run(self.repo, "--branch", "nope")
		self.assertEqual(code, 1)
		self.assertTrue(any("does not exist" in reason for reason in out["reasons"]))


if __name__ == "__main__":
	unittest.main()
