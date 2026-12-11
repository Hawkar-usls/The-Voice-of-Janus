# The Voice of Janus

**Geometry → Resonance → Sound.**

`The-Voice-of-Janus` is the executable audio branch of JANUS: JSON describes geometry, evidence boundaries, presets and render instructions; Python performs deterministic acoustic calculations and DSP rendering.

## Design rule

```text
JSON = contract / configuration / provenance / receipt
Python = calculation / validation / DSP / rendering
AI audio = optional texture layer, never the precision-frequency authority
```

## Initial pipeline

```text
GEOMETRY
  -> MODAL_SOLVER
  -> EVIDENCE_GATE
  -> PHYSICAL_MODAL_BANK
  -> OPTIONAL_CREATIVE_TRANSLATION
  -> WAV_RENDER
  -> PROVENANCE_RECEIPT
```

The first implementation models rectangular chambers with:

`f_pqr = (c / 2) * sqrt((p/Lx)^2 + (q/Ly)^2 + (r/Lz)^2)`

where `p,q,r` are non-negative integers and are not all zero.

## Repository layout

- `data/` — canonical JSON instructions and system contracts.
- `presets/` — JSON room/chamber presets.
- `src/` — Python implementation.
- `receipts/` — generated provenance receipts; large audio should not be committed by default.

## First run

```bash
python src/voice_of_janus.py presets/great_pyramid_kings_chamber.example.json --out voice_of_janus.wav --receipt receipts/last_render.json
```

The Great Pyramid preset is explicitly **illustrative/model-based** until its dimensions and acoustic measurements are source-verified.

## Epistemic boundary

- A chamber can support acoustic eigenmodes and standing waves.
- A room has many modes, not one universal magical frequency.
- Predicted modal frequencies are not the same thing as measured resonances.
- Structural vibration modes and air-acoustic room modes are separate phenomena.
- Creative octave translation must preserve the original physical frequency in metadata.
- Generative audio systems may be used later for texture/orchestration, but exact frequency synthesis belongs to deterministic DSP.

**METAPHOR != PHYSICS**

## VOICE R2 — Native expressive intelligence

**Status: implementation candidate · live native text and neural WAV HOLD.**  
**Status recorded:** 2026-12-11, Europe/Kyiv. This is a dated engineering status, not a live heartbeat.

The original frozen OSIRIS recitation, geometry, resonance and sonification
remain unchanged. The new free-text edge consumes an authorized Russian
text payload from the native computation path and uses the existing Silero
larynx. It does not generate, translate, correct or independently authenticate
the text. The trusted NEXUS caller must verify native trace and checkpoint
provenance before supplying the expected request digest.

- [Registry lineage, mechanisms, algorithms, gates](data/VOICE_R2_NATIVE_EXPRESSIVE_INTELLIGENCE.json)
- [Free-text executor](src/free_text_voice_adapter.py)
- [Contract tests (not a capability exam)](tests/test_free_text_voice_adapter.py)
- [CI and runtime status](https://github.com/Hawkar-usls/The-Voice-of-Janus/actions)

Run only with a trusted, locally provisioned Silero package (the model pin
must be obtained independently via KEY; never from the request). The model
directory must not be writable by untrusted callers.

```bash
python src/free_text_voice_adapter.py request.json \
  --expected-request-sha "$TRUSTED_REQUEST_SHA" \
  --model models/v5_5_ru.pt --expected-model-sha "$TRUSTED_MODEL_SHA" \
  --out-root outputs/voice-r2 --execute
```

Result is a request-addressed directory containing a WAV and receipt.
Replays in the same output root fail closed. An interrupted reservation
requires explicit inspection before cleanup; no automatic playback.
A successful render is not a speech-generation, semantic-accuracy or GS pass.
Live NEXUS dispatch, real native token evidence, trusted model availability
and three causal CONDUCTOR generations remain separate admission gates.

## VOICE R2.2 — Semantic expression

**Status: native UTF-8 recovery verified; semantic admission HOLD.**  
**Evidence date:** 2026-12-11 (Europe/Kyiv).

| Evidence | Result |
|---|---|
| Corrected contract CI | [47/47](https://github.com/Hawkar-usls/The-Voice-of-Janus/actions/runs/48770166725) |
| Historical native replay | [2/2 valid UTF-8; 0/2 meaningful answers on operator review](https://github.com/Hawkar-usls/-Terminal-for-Janus/actions/runs/48770192626) |
| Protected learning candidate | [R2.2 paired experiment](https://github.com/Hawkar-usls/The-Voice-of-Janus/actions/runs/48772385153) — consult actual run, no promotion |
| Native audio / live NEXUS | HOLD |

The original byte model and MAAT numerical guard are reused. The archived
AKINATOR owner selections are split by question ID; only the first recorded
selection is the bounded supervised target. The frozen anchor is never a
training source. Naive and KL-protected candidates share the same parent,
data, steps and seed. Raw outputs and exact reload checks are retained.
Neither UTF-8 correctness, loss reduction nor a workflow success is a free
speech or GS certification. EGO/SNAP independent admission, live NEURALESE,
RIVER/AUTODIDACT and durable NIMB custody remain unverified.

- [R2.2 learning code](src/semantic_expression_r22.py)
- [Full Meta Registry lineage and experiment contract](data/VOICE_R2_NATIVE_EXPRESSIVE_INTELLIGENCE.json)
