# Synthetic XR Workload

This workload is a procedural, seed-driven emulation of an XR medical-training data stream. It stores the seed, YAML parameters, aggregate manifest, and per-class totals; generated payload bytes are regenerated on demand and are not stored. No PHI, patient data, or human-subject data are used.

The workload models message size and cadence, not clinical semantics. Crypto overhead in this harness depends on payload size, message rate, channel condition, and enabled cryptographic operations, not on the medical meaning of the payload bytes.

## Regeneration Inputs

- Seed: `20260617`
- Session length: 600.00 s
- Refresh rate: 90 Hz
- Total messages: 56,018
- Total bytes: 18,735,998
- Stored payload bytes: 0
- Config source: `configs/default.yaml`
- Manifest files: `paper/WORKLOAD_MANIFEST.json`, `paper/WORKLOAD_MANIFEST.csv`, `paper/WORKLOAD_MANIFEST.tex`

Use this command to regenerate the manifest and workload description from the recorded seed and YAML parameters:

```bash
OQS_INSTALL_PATH="$(pwd)/.local/oqs" PATH="$(pwd)/.venv/bin:$PATH" \
  .venv/bin/python -m pqcxr_harness workload --config configs/default.yaml
```

Determinism is tested by comparing message class, scheduled time, payload size, and SHA-256 payload hash for repeated generation with the same seed.

## Message Taxonomy

| Class | Arrival model | Size model | Count | Total bytes | Mean B | Min B | Max B | Citation placeholder |
|---|---|---|---:|---:|---:|---:|---:|---|
| `pose_tracking` | Periodic at frame rate, 90 Hz | Struct-packed timestamp, position[3], quaternion[4], frame id, user id, padded to 64 B | 54,000 | 3,456,000 | 64.00 | 64 | 64 | XR pose/update packet sizes and refresh cadences; replace with final literature citation. |
| `interaction_event` | Poisson arrivals, lambda=3.0 events/s | Struct-packed timestamp/event ids plus bounded uniform padding, 64-512 B | 1,897 | 552,175 | 291.08 | 64 | 512 | Interactive medical-training event cadence and payload size; replace with final literature citation. |
| `twin_asset_delta` | Periodic every 5.0 s | Struct-packed object/version header plus bounded lognormal payload, median=65536 B, sigma=1.0, range 10240-2097152 B | 119 | 14,726,799 | 123,754.61 | 10,240 | 2,097,152 | Digital-twin asset delta size/rate model; replace with final literature citation. |
| `imaging_payload` | Periodic every 30.0 s | Disabled in the default run; Struct-packed object/version header plus bounded lognormal payload, median=262144 B, sigma=1.1, range 51200-5242880 B | 0 | 0 | n/a | n/a | n/a | Optional imaging payload size/rate model; replace with final literature citation. |
| `session_auth` | Scheduled at session start and every 300.0 s | Struct-packed timestamp/auth id/nonce, padded to 512 B | 2 | 1,024 | 512.00 | 512 | 512 | Session authentication/re-authentication cadence; replace with final protocol citation. |

## Validity Statement

This synthetic workload is intended for networking/QoS feasibility measurement. It captures configurable packet classes, rates, and size distributions for a simulated XR session, but it does not model full application semantics, real clinical content, user behavior, physical headset tracking, display scanout, rendering-engine internals, or a complete production network stack.

The robust comparison target is relative cryptographic overhead across classical, PQC, and hybrid channel conditions under the same regenerated message stream. Absolute modeled latency values are platform- and configuration-dependent.
