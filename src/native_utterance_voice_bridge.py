"""Prepare a VOICE R2 request from an independently pinned native speech record.

This is a preparation boundary, NOT proof of model origin or audio rendering.
The caller must independently verify record provenance, source revision and
checkpoint bytes before providing --expected-record-sha and --checkpoint-sha.
"""
import argparse
import hashlib
import json
import re
from pathlib import Path
from free_text_voice_adapter import SCHEMA, CONTROL, digest, validate

HEX = re.compile(r"[0-9a-f]{64}\Z")
REV = re.compile(r"[0-9a-f]{40}\Z")
REPO = "Hawkar-usls/Janus-Demiurge"

def prepare(record, *, expected_record_sha, revision, cycle_id, checkpoint_sha):
    if not isinstance(record, dict):
        raise ValueError("INVALID_RECORD")
    if not all(isinstance(x, str) and HEX.fullmatch(x) for x in (expected_record_sha, checkpoint_sha)):
        raise ValueError("INVALID_TRUSTED_PIN")
    if not isinstance(revision, str) or not REV.fullmatch(revision):
        raise ValueError("INVALID_REVISION")
    if not isinstance(cycle_id, str) or not re.fullmatch(r"[A-Za-z0-9_.-]{1,128}", cycle_id):
        raise ValueError("INVALID_CYCLE")
    if digest(record) != expected_record_sha:
        raise ValueError("RECORD_PIN_MISMATCH")
    if record.get("schema") != "janus.essence.voice_mesh.qwen_spoken_turn/5.1":
        raise ValueError("UNSUPPORTED_NATIVE_RECORD")
    if record.get("source_repo") != REPO or record.get("model_weights_loaded_for_fresh_inference") is not True:
        raise ValueError("NO_NATIVE_INFERENCE_ATTESTATION")
    if record.get("status") != "NEW_MODEL_SPEECH_UNTRUSTED_RESEARCH_QUESTION":
        raise ValueError("NOT_A_SPEECH_RECORD")
    if record.get("execution_allowed") is not False or record.get("auto_dispatch_from_speech") is not False:
        raise ValueError("UNSAFE_SPEECH_AUTHORITY")
    if record.get("model_adapter_sha256") != checkpoint_sha:
        raise ValueError("CHECKPOINT_PIN_MISMATCH")
    text = record.get("raw_model_statement")
    request = {"schema": SCHEMA, "source": {
        "repository": REPO, "revision": revision, "cycle_id": cycle_id,
        "native_trace_sha256": expected_record_sha, "checkpoint_sha256": checkpoint_sha},
        "text": text, "language": "ru", "control": dict(CONTROL)}
    request["request_sha256"] = digest(request)
    validate(request, request["request_sha256"])
    return request

def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("record", type=Path)
    p.add_argument("--expected-record-sha", required=True)
    p.add_argument("--revision", required=True)
    p.add_argument("--cycle-id", required=True)
    p.add_argument("--checkpoint-sha", required=True)
    p.add_argument("--out", type=Path, required=True)
    a = p.parse_args()
    raw = a.record.read_bytes()
    if len(raw) > 65536:
        p.error("record too large")
    record = json.loads(raw)
    request = prepare(record, expected_record_sha=a.expected_record_sha,
                      revision=a.revision, cycle_id=a.cycle_id,
                      checkpoint_sha=a.checkpoint_sha)
    if a.out.exists() or a.out.is_symlink():
        raise FileExistsError("REQUEST_CREATE_ONCE")
    a.out.parent.mkdir(parents=True, exist_ok=True)
    with a.out.open("x", encoding="utf-8") as f:
        json.dump(request, f, ensure_ascii=False, indent=2)
        f.write("\n")
    print(json.dumps({"status": "PREPARED_NOT_RENDERED", "request_sha256": request["request_sha256"],
                      "native_origin_independently_verified": False,
                      "audio_rendered": False, "automatic_playback": False}))

if __name__ == "__main__":
    main()
