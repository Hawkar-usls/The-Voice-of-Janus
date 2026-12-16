"""Contract-only tests: no neural origin, WAV or semantic capability claims."""
import copy
import sys
import unittest
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from native_utterance_voice_bridge import prepare
from free_text_voice_adapter import digest, validate

CHECKPOINT = "c" * 64
REVISION = "a" * 40
def record():
    return {"schema": "janus.essence.voice_mesh.qwen_spoken_turn/5.1",
            "source_repo": "Hawkar-usls/Janus-Demiurge",
            "model_weights_loaded_for_fresh_inference": True,
            "model_adapter_sha256": CHECKPOINT,
            "status": "NEW_MODEL_SPEECH_UNTRUSTED_RESEARCH_QUESTION",
            "raw_model_statement": "Как проверить наследуемую память?",
            "execution_allowed": False, "auto_dispatch_from_speech": False}

def run(r, pin=None):
    return prepare(r, expected_record_sha=pin or digest(r), revision=REVISION,
                   cycle_id="speech-contract-only", checkpoint_sha=CHECKPOINT)

class NativeBridgeContractTests(unittest.TestCase):
    def test_prepares_existing_voice_contract(self):
        req = run(record())
        self.assertEqual(validate(req, req["request_sha256"]), req["request_sha256"])
        self.assertFalse(req["control"]["automatic_playback"])
        self.assertEqual(req["source"]["native_trace_sha256"], digest(record()))
    def test_rejects_tampered_record(self):
        r = record()
        pin = digest(r)
        r["raw_model_statement"] = "Подмена"
        with self.assertRaisesRegex(ValueError, "RECORD_PIN_MISMATCH"):
            run(r, pin)
    def test_rejects_false_attestation_and_authority(self):
        for key, value in [("model_weights_loaded_for_fresh_inference", False),
                           ("auto_dispatch_from_speech", True),
                           ("execution_allowed", True),
                           ("model_adapter_sha256", "d"*64),
                           ("raw_model_statement", "English only")]:
            with self.subTest(key=key):
                r = record()
                r[key] = value
                with self.assertRaises(ValueError):
                    run(r)
if __name__ == "__main__":
    unittest.main()
