"""Prevent the dashboard and documented live execution prompts diverging."""
import json
import pathlib
import unittest

ROOT = pathlib.Path(__file__).resolve().parents[1]

class LivePromptTests(unittest.TestCase):
    def test_live_prompt_matches_documentation(self):
        app = (ROOT / "docs/mobile/app.mjs").read_text(encoding="utf-8")
        line = next(line for line in app.splitlines() if line.startswith("const CHATGPT_PUBLISH="))
        prompt = json.loads(line[len("const CHATGPT_PUBLISH="):-1])
        guide = (ROOT / "docs/CHATGPT-SETUP.md").read_text(encoding="utf-8")
        self.assertIn("\x60\x60\x60text\n" + prompt + "\n\x60\x60\x60", guide)
        for marker in ("history/publication-index.json", "hashlib.sha256", "casefold()", "create_file", "scheduled_at", "4.5", "state/<digest>.json", "never retry blindly", "exactly one authorized create_file call"):
            self.assertIn(marker, prompt)
        self.assertNotIn("SalamCircle/postforge-ai-private", prompt)
        self.assertIn("Optional recurring daily publication", guide)

if __name__ == "__main__":
    unittest.main()
