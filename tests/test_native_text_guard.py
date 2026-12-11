import base64
import hashlib
import sys
import unittest
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from native_text_guard import allowed_tokens, validate_native_row

class NativeGuardTests(unittest.TestCase):
    def test_budget(self):
        self.assertNotIn(0xd1, allowed_tokens(b"", 1))
        self.assertIn(0xd1, allowed_tokens(b"", 2))
        self.assertNotIn(257, allowed_tokens(bytes([0xd1]), 1))
    def test_continuation(self):
        self.assertEqual(allowed_tokens(bytes([0xd1]), 1), list(range(0x80, 0xc0)))
        self.assertNotIn(0x80, allowed_tokens(b"", 5))
        self.assertNotIn(0xa0, allowed_tokens(bytes([0xed]), 2))
        self.assertNotIn(0x80, allowed_tokens(bytes([0xe0]), 2))
    def test_trace(self):
        raw = "Янус".encode()
        row = {"status":"NATIVE_RAW_OUTPUT", "generated_token_ids":list(raw)+[257],
               "raw_text":raw.decode(), "raw_bytes_base64":base64.b64encode(raw).decode(),
               "raw_bytes_sha256":hashlib.sha256(raw).hexdigest()}
        self.assertEqual(validate_native_row(row), "Янус")
        row["raw_text"] = "Подмена"
        with self.assertRaises(ValueError):
            validate_native_row(row)
