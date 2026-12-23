import pathlib
import re
import unittest

ROOT = pathlib.Path(__file__).resolve().parent.parent
INDEX = ROOT / "web" / "index.html"
SCRIPT = ROOT / "web" / "prism.js"


class DemoFiles(unittest.TestCase):
    def test_files_exist(self):
        self.assertTrue(INDEX.is_file(), "web/index.html missing")
        self.assertTrue(SCRIPT.is_file(), "web/prism.js missing")

    def test_no_external_resources(self):
        for path in (INDEX, SCRIPT):
            text = path.read_text(encoding="utf-8")
            self.assertNotIn("http://", text, f"external URL in {path.name}")
            self.assertNotIn("https://", text, f"external URL in {path.name}")
            self.assertIsNone(
                re.search(r"""(?:src|href)\s*=\s*["']//""", text),
                f"protocol-relative resource in {path.name}",
            )
            self.assertNotIn("@import", text, f"CSS import in {path.name}")
            self.assertIsNone(
                re.search(r"url\(\s*['\"]?[^)'\"]+", text),
                f"CSS url() resource in {path.name}",
            )

    def test_local_script_is_the_only_script(self):
        text = INDEX.read_text(encoding="utf-8")
        self.assertIn('<script src="prism.js"></script>', text)
        self.assertEqual(text.count("<script"), 1)

    def test_research_toy_banner_present(self):
        text = INDEX.read_text(encoding="utf-8")
        self.assertIn("RESEARCH TOY", text)
        self.assertIn("Do not use in production", text)
        self.assertIn("in-browser simulation", text.lower())

    def test_controls_and_counters_present(self):
        text = INDEX.read_text(encoding="utf-8")
        for element_id in (
            "k", "n", "dropped", "compromised",
            "counter-arrived", "counter-reconstructed",
            "counter-attacker", "counter-learns", "verdict",
        ):
            self.assertIn(f'id="{element_id}"', text, f"missing #{element_id}")
        # k is bounded 2..5 and n reaches 9, per the contract slice.
        self.assertRegex(text, r'id="k" min="2" max="5"')
        self.assertRegex(text, r'id="n"[^>]*max="9"')

    def test_loading_and_reduced_motion(self):
        html = INDEX.read_text(encoding="utf-8")
        js = SCRIPT.read_text(encoding="utf-8")
        self.assertIn("Loading simulation", html)
        self.assertIn("prefers-reduced-motion", html)
        self.assertIn("prefers-reduced-motion", js)
        self.assertIn('aria-live="polite"', html)


if __name__ == "__main__":
    unittest.main()
