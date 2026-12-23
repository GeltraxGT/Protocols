import unittest

class Scaffold(unittest.TestCase):
    def test_contract_exists(self):
        with open('CONTRACT.md') as f:
            self.assertIn('RESEARCH TOY', f.read())

if __name__ == '__main__':
    unittest.main()
