import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
from build_source_package import validate_path

class SourcePathTests(unittest.TestCase):
    def test_allowed(self):
        for name in ("LICENSE", ".env.example", "backend/app.py", "docs/README.md"):
            validate_path(name)

    def test_restricted(self):
        for name in ("../a", "/a", "a//b", "a/./b", "a\\b", "a:b", ".env", ".env.local", "x/.env.prod", "backups/x.txt", "a/RELEASED-PRIVATE/a.txt", "a.pdf", "secret.pem", "model.gguf"):
            with self.subTest(name=name), self.assertRaises(ValueError):
                validate_path(name)
