"""tools/repo_hygiene.py: refuses unlisted CI workflows, tracked build output and the old GitHub
Pages leftovers; an empty or unreadable checkout is "could not check" (2), never clean."""
import os
import subprocess
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
TOOL = os.path.join(HERE, "repo_hygiene.py")


class RepoHygiene(unittest.TestCase):
    def setUp(self):
        self.root = tempfile.mkdtemp()
        subprocess.run(["git", "init", "-q", self.root], check=True)
        self.add("content/_index.md")

    def add(self, rel):
        p = os.path.join(self.root, rel)
        os.makedirs(os.path.dirname(p), exist_ok=True)
        open(p, "w").write("x\n")
        subprocess.run(["git", "-C", self.root, "add", rel], check=True)

    def run_check(self):
        r = subprocess.run([sys.executable, TOOL, "check", self.root], capture_output=True, text=True)
        return r.returncode, r.stdout + r.stderr

    def test_clean_tree_passes(self):
        self.assertEqual(self.run_check()[0], 0)

    def test_any_workflow_is_refused(self):
        # Not just deploy-pages: an allowlist refuses a workflow nobody has heard of.
        self.add(".github/workflows/anything.yml")
        rc, out = self.run_check()
        self.assertEqual(rc, 1)
        self.assertIn("anything.yml", out)

    def test_codeowners_is_fine(self):
        self.add(".github/CODEOWNERS")
        self.assertEqual(self.run_check()[0], 0)

    def test_tracked_build_output_is_refused(self):
        for rel in ("public/index.html", "resources/_gen/assets/x.css"):
            with self.subTest(rel=rel):
                self.setUp()
                self.add(rel)
                self.assertEqual(self.run_check()[0], 1)

    def test_root_leftovers_are_refused(self):
        for rel in ("CNAME", "index.html"):
            with self.subTest(rel=rel):
                self.setUp()
                self.add(rel)
                self.assertEqual(self.run_check()[0], 1)

    def test_nested_index_html_is_fine(self):
        self.add("layouts/index.html")
        self.add("static/public/note.txt")
        self.assertEqual(self.run_check()[0], 0)

    def test_empty_checkout_could_not_check(self):
        empty = tempfile.mkdtemp()
        subprocess.run(["git", "init", "-q", empty], check=True)
        r = subprocess.run([sys.executable, TOOL, "check", empty], capture_output=True, text=True)
        self.assertEqual(r.returncode, 2)

    def test_not_a_repo_could_not_check(self):
        r = subprocess.run([sys.executable, TOOL, "check", tempfile.mkdtemp()], capture_output=True, text=True)
        self.assertEqual(r.returncode, 2)


if __name__ == "__main__":
    unittest.main()
