"""Bounded free-text audio edge. Reuses original local Silero larynx.

The trusted caller must authenticate the native text outside this module.
A request hash alone proves integrity, not native origin. No text generation.
"""
from __future__ import annotations

import argparse
import array
import hashlib
import hmac
import json
import math
import re
import shutil
import sys
import time
import wave
from pathlib import Path

from neural_larynx_silero import synthesize_to_wav, split_text_chunks, sha256_path

SCHEMA = "janus.voice.free_text_request.v1"
SOURCES = {"Hawkar-usls/Demi_Head", "Hawkar-usls/Janus-Demiurge",
           "Hawkar-usls/-Terminal-for-Janus"}
HEX64 = re.compile(r"[0-9a-f]{64}")
REVISION = re.compile(r"[0-9a-f]{40}")
MAX_TEXT = 4000
CONTROL = {"local_file_render_only": True, "explicit_audio_intent": True,
           "network_io_permitted": False, "automatic_playback": False,
           "authority_delta": 0}


def digest(obj):
    return hashlib.sha256(json.dumps(obj, ensure_ascii=False, sort_keys=True,
        separators=(",", ":"), allow_nan=False).encode("utf-8")).hexdigest()


def require_hash(value):
    if not isinstance(value, str) or not HEX64.fullmatch(value):
        raise ValueError("INVALID_SHA256")
    return value


def validate(request, expected_request_sha):
    require_hash(expected_request_sha)
    if not isinstance(request, dict) or set(request) != {
        "schema", "source", "text", "language", "control", "request_sha256"}:
        raise ValueError("INVALID_FIELDS")
    if request["schema"] != SCHEMA or request["language"] != "ru":
        raise ValueError("UNSUPPORTED_SCHEMA_OR_LANGUAGE")
    if digest(request["control"]) != digest(CONTROL):
        raise ValueError("INVALID_CONTROL")
    source = request["source"]
    if not isinstance(source, dict) or set(source) != {
        "repository", "revision", "cycle_id", "native_trace_sha256", "checkpoint_sha256"}:
        raise ValueError("INVALID_SOURCE")
    if source["repository"] not in SOURCES or not isinstance(source["revision"], str) or not REVISION.fullmatch(source["revision"]):
        raise ValueError("INVALID_SOURCE_REVISION")
    if not isinstance(source["cycle_id"], str) or not re.fullmatch(r"[A-Za-z0-9_.-]{1,128}", source["cycle_id"]):
        raise ValueError("INVALID_CYCLE")
    require_hash(source["native_trace_sha256"])
    require_hash(source["checkpoint_sha256"])
    text = request["text"]
    if not isinstance(text, str) or not text.strip() or len(text) > MAX_TEXT:
        raise ValueError("INVALID_TEXT")
    if any(ord(c) < 32 and c not in "\n\t\r" for c in text) or any(0xD800 <= ord(c) <= 0xDFFF for c in text):
        raise ValueError("INVALID_TEXT_CHARACTER")
    if not re.search(r"[А-Яа-яЁё]", text):
        raise ValueError("NO_RUSSIAN_TEXT")
    if any(len(c) > 700 for c in split_text_chunks(text, 700)):
        raise ValueError("CHUNK_TOO_LONG")
    observed = digest({k: v for k, v in request.items() if k != "request_sha256"})
    if not hmac.compare_digest(require_hash(request["request_sha256"]), observed) or not hmac.compare_digest(expected_request_sha, observed):
        raise ValueError("REQUEST_HASH_MISMATCH")
    return observed


def inspect_wav(path):
    with wave.open(str(path), "rb") as wav:
        frames, rate = wav.getnframes(), wav.getframerate()
        if wav.getnchannels() != 1 or wav.getsampwidth() != 2 or rate != 24000 or not 0 < frames <= rate * 900:
            raise ValueError("INVALID_WAV")
        samples = array.array("h", wav.readframes(frames))
    if sys.byteorder != "little":
        samples.byteswap()
    if len(samples) != frames:
        raise ValueError("TRUNCATED_WAV")
    peak = max(abs(x) for x in samples)
    if peak == 0:
        raise ValueError("SILENT_WAV")
    return {"frames": frames, "sample_rate": rate, "duration_seconds": frames / rate,
            "peak": peak / 32768, "rms": math.sqrt(sum(x*x for x in samples) / frames) / 32768,
            "clipping_rate": sum(abs(x) >= 32767 for x in samples) / frames,
            "wav_sha256": sha256_path(path)}


def execute(request, *, expected_request_sha, model_path, expected_model_sha, out_root):
    request_sha = validate(request, expected_request_sha)
    require_hash(expected_model_sha)
    model_path = Path(model_path).resolve(strict=True)
    if not model_path.is_file() or not hmac.compare_digest(sha256_path(model_path), expected_model_sha):
        raise ValueError("MODEL_PIN_MISMATCH")
    # Caller provisions trusted package in a non-writable runtime directory.
    # Silero loads pickle: do not accept model paths/digests from the request.
    root = Path(out_root).resolve()
    root.mkdir(parents=True, exist_ok=True)
    slot = root / request_sha
    slot.mkdir()  # Exclusive local reservation; existing slot fails closed.
    try:
        stage = slot / ".staging"
        stage.mkdir()
        start = time.monotonic()
        audio = stage / "speech.wav"
        meta = synthesize_to_wav(request["text"], {
            "backend": "silero_v5_5_ru", "speaker": "aidar",
            "sample_rate_hz": 24000, "chunk_max_chars": 700,
            "inter_chunk_pause_s": 0.18, "model_path": str(model_path),
            "allow_model_download": False,
        }, audio)
        if meta["model_sha256"] != expected_model_sha:
            raise ValueError("MODEL_CHANGED")
        stats = inspect_wav(audio)
        receipt = {"schema": "janus.voice.free_text_receipt.v1",
            "status": "RENDERED_NOT_PLAYED", "request_sha256": request_sha,
            "source": request["source"],
            "input_text_sha256": hashlib.sha256(request["text"].encode("utf-8")).hexdigest(),
            "model_sha256": expected_model_sha, "backend": meta["backend_id"],
            "speaker": meta["speaker"], "audio": stats,
            "real_time_factor": (time.monotonic() - start) / stats["duration_seconds"],
            "native_origin_independently_verified": False, "semantic_accuracy_verified": False,
            "network_io_performed": False, "automatic_playback": False,
            "pyramid_dsp_applied": False, "authority_delta": 0, "gs_delta": 0}
        receipt["receipt_sha256"] = digest(receipt)
        (stage / "receipt.json").write_text(json.dumps(receipt, ensure_ascii=False, indent=2)+"\n", encoding="utf-8")
        stage.rename(slot / "result")
        return receipt
    except BaseException:
        shutil.rmtree(slot)
        raise


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("request", type=Path)
    parser.add_argument("--expected-request-sha", required=True)
    parser.add_argument("--model", type=Path, required=True)
    parser.add_argument("--expected-model-sha", required=True)
    parser.add_argument("--out-root", type=Path, required=True)
    parser.add_argument("--execute", action="store_true")
    args = parser.parse_args()
    if not args.execute:
        parser.error("explicit --execute required")
    with args.request.open("rb") as stream:
        raw = stream.read(65537)
    if len(raw) > 65536:
        parser.error("request too large")
    print(json.dumps(execute(json.loads(raw), expected_request_sha=args.expected_request_sha,
        model_path=args.model, expected_model_sha=args.expected_model_sha,
        out_root=args.out_root), ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
