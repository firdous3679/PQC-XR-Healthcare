# Synthetic XR Workload

The workload is a procedural, seed-driven emulation of an XR medical-training data stream. It stores only the seed, YAML parameters, and aggregate manifest; generated payload bytes are regenerated on demand and are not stored. No PHI, patient data, or human-subject data are used.

The workload models message size and cadence, not clinical semantics. Crypto overhead in later phases depends on payload size, message rate, and channel condition, not on payload meaning.

- Seed: `20260617`
- Session length: 600.00 s
- Refresh rate: 90 Hz
- Total messages: 56018
- Total bytes: 18735998

| Class | Count | Total bytes | Mean size B | Min B | Max B | Citation placeholder |
|---|---:|---:|---:|---:|---:|---|
| interaction_event | 1897 | 552175 | 291.08 | 64 | 512 | Interactive medical-training event cadence and payload size; replace with final literature citation. |
| pose_tracking | 54000 | 3456000 | 64.00 | 64 | 64 | XR pose/update packet sizes and refresh cadences; replace with final literature citation. |
| session_auth | 2 | 1024 | 512.00 | 512 | 512 | Session authentication/re-authentication cadence; replace with final protocol citation. |
| twin_asset_delta | 119 | 14726799 | 123754.61 | 10240 | 2097152 | Digital-twin asset delta size/rate model; replace with final literature citation. |

## Regeneration

Use `python -m pqcxr_harness workload --config configs/default.yaml` with the recorded seed and YAML parameters to regenerate the identical message sequence. Determinism is tested by comparing message class, scheduled time, payload size, and SHA-256 payload hash for repeated generation with the same seed.

## Validity Statement

This synthetic workload is intended for networking/QoS feasibility measurement. It captures representative packet classes, rates, and size distributions for a simulated XR session, but it does not model full application semantics, real clinical content, or a complete headset/network stack.
