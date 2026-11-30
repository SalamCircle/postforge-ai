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

    def test_maintenance_preserves_claims_and_is_idempotent(self):
        import datetime
        from scripts.publication_index import maintain
        with tempfile.TemporaryDirectory() as tmp:
            root = pathlib.Path(tmp)
            (root / "state").mkdir()
            (root / "queue").mkdir()
            for status in ("published", "claimed", "pending"):
                key = fingerprint(status)
                name = status + ".json"
                (root / "queue" / name).write_text(json.dumps({"text": status, "date": "2026-11-27"}))
                if status != "pending":
                    d = {"fingerprint": key, "status": status, "queue": name}
                    if status == "published":
                        d["post_id"] = "urn:li:share:123"
                    (root / "state" / (key + ".json")).write_text(json.dumps(d))
            now = datetime.datetime(2026, 11, 29, tzinfo=datetime.timezone.utc)
            self.assertTrue(maintain(root, now))
            self.assertTrue((root / "history/queue/published.json").exists())
            self.assertFalse((root / "queue/published.json").exists())
            self.assertTrue((root / "queue/claimed.json").exists())
            self.assertTrue((root / "queue/pending.json").exists())
            self.assertEqual(len(snapshot(root)["receipts"]), 2)
            self.assertFalse(maintain(root, now + datetime.timedelta(hours=47)))
            self.assertTrue(maintain(root, now + datetime.timedelta(hours=48)))

    def test_verified_index_binds_input_bytes(self):
        import hashlib
        from scripts.publication_index import write_index
        with tempfile.TemporaryDirectory() as tmp:
            root = pathlib.Path(tmp)
            (root / "queue").mkdir()
            p = root / "queue/example.json"
            p.write_text(json.dumps({"text": "Example", "date": "2026-11-30"}))
            write_index(root)
            index = json.loads((root / "history/publication-index.json").read_text())
            data = p.read_bytes()
            expected = hashlib.sha1(b"blob " + str(len(data)).encode() + bytes([0]) + data).hexdigest()
            self.assertEqual(index["inputs"]["queue/example.json"], expected)
            self.assertEqual(index["topics"]["queue/example.json"], "Example")
            self.assertEqual(index["queue"]["example.json"]["status"], "pending")
