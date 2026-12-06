import json
import tempfile
import unittest
from pathlib import Path
from scripts.publish import fingerprint, duplicate

class DuplicateTests(unittest.TestCase):
    def test_normalized(self):
        self.assertEqual(fingerprint("Hello, WORLD!"), fingerprint("hello world"))
    def test_portable_fingerprint_vectors(self):
        vectors = (
            ("abc", "ba7816bf8f01cfea414140de5dae2223b00361a396177a9cb410ff61f20015ad"),
            ("  ＡＢＣ!! ", "ba7816bf8f01cfea414140de5dae2223b00361a396177a9cb410ff61f20015ad"),
            ("Straße—CAFÉ_42", "fe28ef3f0fe47cf8cc606d831ad8d3dbe254a40b5f367e3fa756a6f0e07f78b3"),
        )
        for caption, expected in vectors:
            with self.subTest(caption=caption):
                self.assertEqual(fingerprint(caption), expected)

    def test_previous_claim(self):
        with tempfile.TemporaryDirectory() as folder:
            p = Path(folder)
            (p / "2026-01-01.json").write_text(json.dumps({"status":"claimed","fingerprint":fingerprint("Example post")}))
            self.assertTrue(duplicate({"text":"EXAMPLE POST!"}, p))
            self.assertFalse(duplicate({"text":"Different post"}, p))
