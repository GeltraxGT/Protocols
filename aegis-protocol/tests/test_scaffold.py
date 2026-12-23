import pathlib, unittest
class Scaffold(unittest.TestCase):
    def test_contract_banner(self):
        t = pathlib.Path("CONTRACT.md").read_text()
        self.assertIn("RESEARCH TOY", t)
if __name__ == "__main__":
    unittest.main()
