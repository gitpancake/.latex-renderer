import subprocess
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
ALLOWED_MARKDOWN = {"README.md", "CLAUDE.md"}
FIXTURES = "tests/fixtures/"


def tracked_files():
    done = subprocess.run(["git", "ls-files"], cwd=ROOT, capture_output=True, text=True, check=True)
    return done.stdout.splitlines()


@unittest.skipUnless((ROOT / ".git").exists(), "needs a git checkout")
class TrackedFilesTests(unittest.TestCase):
    def test_no_pdf_is_tracked(self):
        self.assertEqual([f for f in tracked_files() if f.lower().endswith(".pdf")], [])

    def test_markdown_is_only_docs_and_fixtures(self):
        stray = [
            f for f in tracked_files()
            if f.lower().endswith(".md") and f not in ALLOWED_MARKDOWN and not f.startswith(FIXTURES)
        ]
        self.assertEqual(stray, [])


if __name__ == "__main__":
    unittest.main()
