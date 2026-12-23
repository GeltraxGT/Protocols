import pathlib
import unittest

ROOT = pathlib.Path(__file__).resolve().parents[1]


class ScaffoldTest(unittest.TestCase):
    def test_contract_and_licence_exist(self):
        self.assertIn("Bonsai Protocol", (ROOT / "CONTRACT.md").read_text())
        self.assertIn("MIT License", (ROOT / "LICENSE").read_text())


if __name__ == "__main__":
    unittest.main()
