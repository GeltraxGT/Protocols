"""Static checks for the Slice C demo (no browser needed)."""
import pathlib
import re
import unittest

ROOT = pathlib.Path(__file__).resolve().parent.parent
WEB = ROOT / "web"


def read(path):
    return path.read_text(encoding="utf-8")


class TestDemoFiles(unittest.TestCase):
    def test_files_exist(self):
        for rel in ("web/index.html", "web/pollinator.js", "web/style.css",
                    "index.html"):
            self.assertTrue((ROOT / rel).is_file(), rel)

    def test_root_redirects_to_web(self):
        root = read(ROOT / "index.html")
        self.assertIn('url=web/', root)
        self.assertIn('href="web/"', root)

    def test_no_external_resources(self):
        for path in (WEB / "index.html", WEB / "pollinator.js",
                     WEB / "style.css", ROOT / "index.html"):
            text = read(path)
            self.assertNotRegex(text, r"https?://", str(path))
            self.assertNotRegex(text, r'(?:src|href)\s*=\s*["\']//', str(path))
            self.assertNotIn("@import", text, str(path))

    def test_simulation_label_visible(self):
        html = read(WEB / "index.html")
        self.assertIn("Simulation", html)
        self.assertIn("toy model", html)

    def test_loading_state_present(self):
        html = read(WEB / "index.html")
        self.assertIn('id="loading"', html)
        self.assertIn("Loading simulation", html)

    def test_policy_and_contaminant_toggles_present(self):
        html = read(WEB / "index.html")
        for value in ("open", "selective", "strict", "registry"):
            self.assertIn(f'value="{value}"', html)
        self.assertIn('id="contaminant"', html)

    def test_counters_present(self):
        html = read(WEB / "index.html")
        for element_id in ("coverage", "contamination", "cross",
                           "rejections", "summary"):
            self.assertIn(f'id="{element_id}"', html)
        for word in ("Coverage", "Contamination", "Cross-pollinations",
                     "Rejections"):
            self.assertIn(word, html)

    def test_canvas_and_local_assets(self):
        html = read(WEB / "index.html")
        self.assertIn("<canvas", html)
        self.assertIn('src="pollinator.js"', html)
        self.assertIn('href="style.css"', html)

    def test_keyboard_and_reduced_motion(self):
        js = read(WEB / "pollinator.js")
        self.assertIn("prefers-reduced-motion", js)
        self.assertIn("keydown", js)
        css = read(WEB / "style.css")
        self.assertIn("prefers-reduced-motion", css)

    def test_js_mirrors_contract_rules(self):
        js = read(WEB / "pollinator.js")
        # Selective: foreign grains only at fitness >= 0.7.
        self.assertIn("SELECTIVE_THRESHOLD = 0.7", js)
        self.assertIn("grain.fitness >= SELECTIVE_THRESHOLD", js)
        # Strict: own species only. Open: accept all.
        self.assertIn('policy === "strict"', js)
        self.assertIn("grain.origin === flower.species", js)
        self.assertIn('policy === "open"', js)
        # Contaminant mimics high fitness; harm is ground truth only.
        self.assertRegex(js, r'kind: "contaminant"[^}]*fitness: 0\.95')
        self.assertIn("harmful: true", js)
        # Registry mode: flowers poll a central registry.
        self.assertIn("registryTick", js)
        self.assertIn("REGISTRY_BANDWIDTH", js)
        # Flowers carry species + knowledge; bees have finite capacity.
        self.assertIn("knowledge: new Set()", js)
        self.assertIn("BEE_CAPACITY = 3", js)


if __name__ == "__main__":
    unittest.main()
