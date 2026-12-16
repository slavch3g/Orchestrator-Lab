"""Run locally with python3 -B tools/test_check_publication.py. Only temporary Git fixtures."""
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
import uuid

SCRIPT = Path(__file__).with_name("check_publication.py").resolve()


class PublicationTest(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.env = dict(PATH=os.environ["PATH"], HOME=str(self.root), GIT_CONFIG_NOSYSTEM="1",
                        GIT_CONFIG_GLOBAL=os.devnull, GIT_ALLOW_PROTOCOL="file",
                        GIT_AUTHOR_NAME="Example", GIT_COMMITTER_NAME="Example",
                        GIT_AUTHOR_EMAIL="example@example.invalid",
                        GIT_COMMITTER_EMAIL="example@example.invalid")
        self.git("init", "-q")
        self.base = self.commit("Fixture baseline")
        self.value = str(uuid.UUID(int=42))

    def git(self, *args):
        return subprocess.check_output(["git", *args], cwd=self.root, env=self.env,
                                       stderr=subprocess.PIPE, text=True).strip()

    def commit(self, msg):
        self.git("add", ".")
        self.git("commit", "-q", "--allow-empty", "-m", msg)
        return self.git("rev-parse", "HEAD")

    def scan(self, code, base=None, head=None):
        result = subprocess.run([sys.executable, "-B", str(SCRIPT), "--base",
                                 base or self.base, "--head", head or self.git("rev-parse", "HEAD")],
                                env=self.env, cwd=self.root, capture_output=True, text=True)
        log = result.stdout + result.stderr
        self.assertEqual(result.returncode, code, log)
        self.assertNotIn(self.value, log)
        self.assertNotIn(self.env["GIT_AUTHOR_EMAIL"], log)
        self.assertNotIn(str(self.root), log)
        return log

    def test_synthetic_and_source_link(self):
        url = "https://linear.app/ai-reference-library/issue/LLM-1/example#comment-" + self.value
        (self.root / "example").write_text("thread-A /Users/synthetic/example " + url)
        self.commit("Public instructions")
        self.assertIn("Manual review", self.scan(0))

    def test_removed_at_head_still_blocks(self):
        path = self.root / "README.md"
        path.write_text("Outer thread\n" + self.value)
        first = self.commit("Initial")
        path.unlink()
        self.commit("Later removal")
        self.assertIn(first[:12], self.scan(1))

    def test_private_path(self):
        (self.root / "notes").write_text("/Users/" + "sample-person/notes")
        self.commit("Private path")
        self.assertNotIn("sample-person", self.scan(1))

    def test_message(self):
        self.commit("turn " + self.value)
        self.assertIn("message", self.scan(1))

    def test_filename(self):
        (self.root / self.value).write_text("a")
        self.commit("Example file")
        self.assertIn("path #", self.scan(1))

    def test_author(self):
        self.env["GIT_AUTHOR_NAME"] = self.value
        self.commit("Identity example")
        self.assertIn("author", self.scan(1))

    def test_committer(self):
        self.env["GIT_COMMITTER_NAME"] = self.value
        self.commit("Identity example")
        self.assertIn("committer", self.scan(1))

    def test_compact_identifier(self):
        (self.root / "record").write_text('{"session_id":"' + "f" * 24 + '"}')
        self.commit("Example")
        self.assertIn("identifier", self.scan(1))

    def test_uninspectable_content(self):
        (self.root / "photo").write_bytes(b"\x00\x01")
        self.commit("Binary")
        self.scan(1)

    def test_wrong_or_incomplete_range(self):
        self.commit("A")
        self.scan(2, head=self.base)
        self.scan(2, base="a" * 40)
        self.scan(2, base="HEAD~1")

    def test_dirty_checkout(self):
        self.commit("A")
        (self.root / "untracked").touch()
        self.scan(2)

    def test_merged_history(self):
        branch = self.git("branch", "--show-current")
        self.git("switch", "-q", "-c", "extra")
        bad = self.commit("Earlier " + self.value)
        self.git("switch", "-q", branch)
        self.git("merge", "-q", "--no-ff", "-m", "Merge fixture", "extra")
        self.assertIn(bad[:12], self.scan(1))


if __name__ == "__main__":
    unittest.main()
