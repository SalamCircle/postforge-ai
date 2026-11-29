import tempfile
import pathlib
import json
import unittest
from scripts.publication_index import snapshot, fingerprint

class PublicationIndexTests(unittest.TestCase):
    def test_claim_and_published_preserved(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = pathlib.Path(tmp)
            (root / "state").mkdir()
            (root / "queue").mkdir()
            for i, status in enumerate(("claimed", "published")):
                text = "Example " + str(i)
                key = fingerprint(text)
                d = {"fingerprint": key, "status": status}
                if status == "published":
                    d["post_id"] = "urn:li:share:123"
                (root / "state" / (key + ".json")).write_text(json.dumps(d))
                (root / "queue" / (str(i) + ".json")).write_text(json.dumps({"text": text, "date": "2026-11-29"}))
            result = snapshot(root)
            self.assertEqual(len(result["receipts"]), 2)
            self.assertEqual(result["queue"]["0.json"]["status"], "claimed")
            self.assertEqual(result["queue"]["1.json"]["status"], "published")

    def test_invalid_receipt_fails_closed(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = pathlib.Path(tmp)
            (root / "state").mkdir()
            (root / "state" / "bad.json").write_text("{}")
            with self.assertRaises(ValueError):
                snapshot(root)
