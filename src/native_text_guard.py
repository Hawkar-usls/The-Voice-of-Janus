"""Native byte-token transport guard; does not create semantic content.

Candidate decoding uses the original model's logits with a UTF-8 admissibility
mask, not a replacement language model. No repair of already emitted bytes.
"""
import codecs
import hashlib
import json
import base64


def allowed_tokens(prefix, remaining):
    """Valid next byte or EOS (257), with enough budget to finish a codepoint."""
    if remaining < 1:
        return []
    decoder = codecs.getincrementaldecoder("utf-8")("strict")
    decoder.decode(prefix, final=False)
    state = decoder.getstate()
    allowed = []
    for token in range(256):
        # Some incremental decoders defer rejecting a forbidden second byte.
        if len(state[0]) == 1:
            first = state[0][0]
            if first == 0xe0 and not 0xa0 <= token <= 0xbf:
                continue
            if first == 0xed and not 0x80 <= token <= 0x9f:
                continue
            if first == 0xf0 and not 0x90 <= token <= 0xbf:
                continue
            if first == 0xf4 and not 0x80 <= token <= 0x8f:
                continue
        decoder.setstate(state)
        try:
            decoder.decode(bytes([token]), final=False)
        except UnicodeDecodeError:
            continue
        pending = decoder.getstate()[0]
        if pending:
            first = pending[0]
            width = 2 if first < 0xe0 else 3 if first < 0xf0 else 4
            if width - len(pending) > remaining - 1:
                continue
        allowed.append(token)
    if not state[0]:
        allowed.append(257)
    return allowed


def generate_utf8(model, ids, max_new_tokens=64, temperature=0.75, top_k=40):
    import torch
    idx = torch.tensor([ids], dtype=torch.long)
    payload = b""
    generated = []
    masked_steps = 0
    model.eval()
    with torch.inference_mode():
        for step in range(max_new_tokens):
            logits, _ = model(idx[:, -model.config.context_length:])
            raw = logits[0, -1, :] / max(0.05, float(temperature))
            allowed = allowed_tokens(payload, max_new_tokens - step)
            mask = torch.full_like(raw, float("-inf"))
            mask[allowed] = raw[allowed]
            masked_steps += int(int(raw.argmax()) not in allowed)
            if top_k > 0:
                values, _ = torch.topk(mask, min(top_k, len(allowed)))
                mask = torch.where(mask < values[-1], torch.full_like(mask, float("-inf")), mask)
            if not torch.isfinite(mask).any():
                raise RuntimeError("NO_ADMISSIBLE_NATIVE_TOKEN")
            token = int(torch.multinomial(torch.softmax(mask, dim=-1), 1).item())
            generated.append(token)
            if token == 257:
                break
            payload += bytes([token])
            idx = torch.cat([idx, torch.tensor([[token]], dtype=torch.long)], dim=1)
    text = payload.decode("utf-8", errors="strict")
    return {"generated_token_ids": generated, "raw_text": text,
            "raw_bytes_base64": base64.b64encode(payload).decode("ascii"),
            "raw_bytes_sha256": hashlib.sha256(payload).hexdigest(),
            "status": "NATIVE_RAW_OUTPUT" if text else "HOLD_EMPTY",
            "argmax_masked_steps": masked_steps, "semantic_admission": False}


def validate_native_row(row):
    if row.get("status") != "NATIVE_RAW_OUTPUT":
        raise ValueError("UPSTREAM_HOLD")
    ids = row.get("generated_token_ids")
    if not isinstance(ids, list) or not ids or any(type(i) is not int or not 0 <= i <= 257 for i in ids):
        raise ValueError("INVALID_TOKEN_TRACE")
    if 256 in ids or 257 in ids[:-1]:
        raise ValueError("INVALID_TOKEN_BOUNDARY")
    payload = bytes(i for i in ids if i < 256)
    text = payload.decode("utf-8", errors="strict")
    if not text.strip() or row.get("raw_text") != text:
        raise ValueError("TEXT_TRACE_MISMATCH")
    if base64.b64decode(row["raw_bytes_base64"], validate=True) != payload:
        raise ValueError("BYTE_TRACE_MISMATCH")
    if hashlib.sha256(payload).hexdigest() != row.get("raw_bytes_sha256"):
        raise ValueError("BYTE_HASH_MISMATCH")
    return text


def prepare_voice_request(receipt, *, trusted_receipt_sha, row_index, semantic_admitted, cycle_id):
    """Pure NEXUS preparation primitive. Caller must verify receipt origin and
    independent semantic approval; a boolean is not proof of either.
    No audio authority is conferred by this function alone.
    """
    from free_text_voice_adapter import SCHEMA, CONTROL, digest, validate
    if receipt.get("schema") != "janus.voice.native.v1" or receipt.get("external_llm") is not False or receipt.get("training") is not False or type(receipt.get("authority_delta")) is not int or receipt["authority_delta"] != 0:
        raise ValueError("INVALID_NATIVE_RECEIPT")
    core = {k: v for k, v in receipt.items() if k != "receipt_sha256"}
    sha = hashlib.sha256(json.dumps(core, sort_keys=True, ensure_ascii=True, separators=(",", ":")).encode("ascii")).hexdigest()
    if sha != receipt.get("receipt_sha256") or sha != trusted_receipt_sha:
        raise ValueError("NATIVE_RECEIPT_HASH_MISMATCH")
    if type(row_index) is not int or not 0 <= row_index < len(receipt["results"]):
        raise ValueError("INVALID_ROW")
    row = receipt["results"][row_index]
    text = validate_native_row(row)
    if semantic_admitted is not True:
        raise ValueError("SEMANTIC_ADMISSION_HOLD")
    request = {"schema": SCHEMA, "source": {"repository": "Hawkar-usls/Janus-Demiurge",
        "revision": receipt["source_commit"], "cycle_id": cycle_id,
        "checkpoint_sha256": receipt["checkpoint_sha256"],
        "native_trace_sha256": digest({"receipt_sha256": sha, "row_index": row_index, "row": row})},
        "text": text, "language": "ru", "control": dict(CONTROL)}
    request["request_sha256"] = digest(request)
    validate(request, request["request_sha256"])
    return request
