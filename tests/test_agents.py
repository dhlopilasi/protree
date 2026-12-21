import unittest
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[1]
AGENTS = ROOT / ".claude" / "agents"
SKILL = ROOT / ".claude" / "skills" / "thesis-cycle" / "SKILL.md"
NAMES = ["literature-reviewer", "experiment-runner", "results-analyst", "implementer", "verifier"]


def frontmatter(path: Path) -> tuple[dict, str]:
    text = path.read_text(encoding="utf-8")
    assert text.startswith("---\n"), path
    head, body = text[4:].split("\n---\n", 1)
    return yaml.safe_load(head), body


def tools(meta: dict) -> list[str]:
    return [t.strip() for t in meta["tools"].split(",")]


class AgentTests(unittest.TestCase):
    def test_agent_frontmatter(self):
        for name in NAMES:
            meta, body = frontmatter(AGENTS / f"{name}.md")
            self.assertEqual(meta["name"], name)
            for key in ("description", "tools", "model"):
                self.assertTrue(meta.get(key), f"{name}: {key}")
            self.assertIn("Must not", body, name)
            self.assertIn("Google Colab", body, name)

    def test_read_only_agents(self):
        for name in ("verifier", "literature-reviewer"):
            t = tools(frontmatter(AGENTS / f"{name}.md")[0])
            self.assertNotIn("Write", t, name)
            self.assertNotIn("Edit", t, name)
            self.assertNotIn("Bash", t, name)

    def test_no_edit_for_runner_and_analyst(self):
        for name in ("experiment-runner", "results-analyst"):
            self.assertNotIn("Edit", tools(frontmatter(AGENTS / f"{name}.md")[0]), name)

    def test_runner_drive_tools_read_only(self):
        t = tools(frontmatter(AGENTS / "experiment-runner.md")[0])
        drive = [x for x in t if "Google_Drive" in x]
        self.assertEqual(sorted(drive), ["mcp__claude_ai_Google_Drive__download_file_content",
                                         "mcp__claude_ai_Google_Drive__read_file_content",
                                         "mcp__claude_ai_Google_Drive__search_files"])

    def test_analyst_paths(self):
        body = frontmatter(AGENTS / "results-analyst.md")[1]
        for s in ("make_table.py", "backfill_legacy.py", "results/", "docs/reference/"):
            self.assertIn(s, body)

    def test_skill(self):
        meta, body = frontmatter(SKILL)
        self.assertEqual(meta["name"], "thesis-cycle")
        self.assertTrue(meta["description"])
        for s in ("docs/decisions.md", "status.json", "make_table.py", "colab_runner.ipynb"):
            self.assertIn(s, body)
        self.assertIn("Only the main session writes `docs/decisions.md`", body)


class NoPersonalEmailTests(unittest.TestCase):
    def test_no_personal_email_in_tracked_text(self):
        """The fork is public: the user's address must never be committed."""
        import re
        import subprocess
        names = subprocess.check_output(["git", "ls-files", ".claude", "docs", "experiments", "tests", "notebooks",
                                         "results"], cwd=ROOT, text=True).splitlines()
        pattern = re.compile(r"[A-Za-z0-9._%+-]+@" + "gmail" + r"\.com")
        bad = [n for n in names if (ROOT / n).is_file()
               and pattern.search((ROOT / n).read_text(encoding="utf-8", errors="ignore"))]
        self.assertEqual(bad, [])


if __name__ == "__main__":
    unittest.main()
