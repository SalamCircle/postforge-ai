import unittest
from io import BytesIO
from PIL import Image, ImageDraw
from unittest.mock import patch
from scripts.publish import render, visual_theme

class VisualLayoutTests(unittest.TestCase):
    def test_variants_and_output_dimensions(self):
        for count in (2, 3, 4):
            visual = {
                "title": "Reliable AI publishing systems",
                "points": ["Review credentials before authorising integrations",
                           "Check original source material before publishing",
                           "Prevent duplicate public messages",
                           "Investigate uncertain API requests before retrying"][:count],
            }
            result = render(visual)
            image = Image.open(BytesIO(result))
            self.assertEqual(image.format, "PNG")
            self.assertEqual(image.size, (1200,1200))
            self.assertGreater(len(result), 15000)

    def test_editorial_visual_is_deterministic_and_number_prefix_is_not_repeated(self):
        visual = {"title": "Think like a cyber defender: the 30-minute challenge",
                  "points": ["Study one adversary technique", "Identify relevant security evidence",
                             "Plan an investigation and check false positives",
                             "Challenge with AI. Verify with evidence."]}
        numbered = dict(visual, points=[f"{i+1:02d} | {point}" for i, point in enumerate(visual["points"])])
        result = render(visual)
        self.assertEqual(result, render(numbered))
        self.assertEqual(result, render(visual))
        image = Image.open(BytesIO(result))
        from scripts.publish import GOLDEN_SPLIT, visual_palette, _rgb, _blend
        palette = visual_palette(visual)
        self.assertEqual(GOLDEN_SPLIT,742)
        self.assertEqual(image.getpixel((0,0)),_rgb(palette["primary"]))
        self.assertEqual(image.getpixel((0,GOLDEN_SPLIT+1)),_blend(_rgb(palette["primary"]),_rgb(palette["text_light"]),0.08))

    def test_custom_palette_and_contrast_validation(self):
        from scripts.publish import validate
        v={"title":"Cyber security lessons","points":["Check alerts","Verify evidence"],
           "design_system":"golden_ratio",
           "palette":{"primary":"#081728","secondary":"#E8BB65","accent":"#70D9DC","text_light":"#F8FAFC"}}
        item={"date":"2030-01-01","text":"Example","visual":v}
        validate(item,"2030-01-01")
        self.assertNotEqual(render(v),render(dict(v,palette=dict(v["palette"],primary="#20152F"))))
        for bad in (dict(v,design_system="other"),dict(v,palette={}),dict(v,palette=dict(v["palette"],accent="#081728")),dict(v,palette=dict(v["palette"],primary="red"))):
            with self.assertRaises(ValueError):
                validate(dict(item,visual=bad),"2030-01-01")

    def test_long_valid_points(self):
        point = "Check the source and verify the evidence before approving automated publication"
        self.assertLessEqual(len(point), 80)
        result = render({"title": "Responsible AI publishing and verification", "points": [point]*4})
        self.assertEqual(Image.open(BytesIO(result)).size, (1200,1200))

    def test_topic_themes_and_long_unbroken_terms(self):
        themes = [visual_theme({"title": t, "points": ["First insight", "Second insight"]})[0] for t in ("Cyber security", "Cloud engineering", "AI models", "Professional habits")]
        self.assertEqual(len(set(themes)), 4)
        for title in ("AI models", "Cloud architecture", "Cyber security", "Professional habits"):
            result = render({"title": title, "points": ["W"*80, "Short takeaway"]})
            self.assertEqual(Image.open(BytesIO(result)).size, (1200,1200))

    def test_standard_visual_has_no_automatic_product_branding(self):
        drawn = []
        original = ImageDraw.ImageDraw.text
        def record(self, xy, text, *args, **kwargs):
            drawn.append(text)
            return original(self, xy, text, *args, **kwargs)
        with patch.object(ImageDraw.ImageDraw, "text", record):
            render({"title": "Cyber security lessons", "points": ["Verify evidence", "Review alerts"]})
        self.assertIn("SECURITY / FIELD NOTES", drawn)
        self.assertIn("Cyber security lessons", drawn)
        for item in ("POSTFORGE AI", "PRO", "PF / AI", "RESEARCH  •  CREATE  •  PUBLISH"):
            self.assertNotIn(item, drawn)
