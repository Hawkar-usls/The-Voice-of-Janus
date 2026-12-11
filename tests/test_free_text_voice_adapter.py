"""Contract checks only; these are NOT neural capability evidence."""
import copy
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from free_text_voice_adapter import SCHEMA, CONTROL, digest, validate, execute


def request():
    r = {"schema": SCHEMA, "source": {"repository": "Hawkar-usls/Demi_Head",
        "revision": "a"*40, "cycle_id": "contract-only",
        "native_trace_sha256": "b"*64, "checkpoint_sha256": "c"*64},
        "language": "ru", "text": "Проверка контракта.", "control": dict(CONTROL)}
    r["request_sha256"] = digest(r)
    return r


class ContractTests(unittest.TestCase):
    def test_valid_contract(self):
        r = request()
        self.assertEqual(validate(r, r["request_sha256"]), r["request_sha256"])

    def test_tampering(self):
        r = request()
        r["text"] += " Изменение."
        with self.assertRaises(ValueError):
            validate(r, r["request_sha256"])

    def test_trusted_digest_mismatch(self):
        r = request()
        with self.assertRaises(ValueError):
            validate(r, "0"*64)

    def test_invalid_payloads_even_if_rehashed(self):
        for field, value in [("text", ""), ("text", "x"*4001), ("text", "a"*701+"я"),
                             ("text", "English only"), ("language", "en"),
                             ("control", {**CONTROL, "automatic_playback": True}),
                             ("control", {**CONTROL, "authority_delta": False})]:
            with self.subTest(field=field, value=str(value)[:20]):
                r = request()
                r[field] = value
                r.pop("request_sha256")
                r["request_sha256"] = digest(r)
                with self.assertRaises(ValueError):
                    validate(r, r["request_sha256"])

    def test_missing_and_wrong_model_fail_before_output(self):
        r = request()
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            model = root / "model.pt"
            output = root / "output"
            args = dict(expected_request_sha=r["request_sha256"], model_path=model,
                        expected_model_sha="a"*64, out_root=output)
            with self.assertRaises(FileNotFoundError):
                execute(r, **args)
            model.write_bytes(b"not a trusted model")
            with self.assertRaises(ValueError):
                execute(r, **args)
            self.assertFalse(output.exists())


if __name__ == "__main__":
    unittest.main()
