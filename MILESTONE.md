# Milestones

## Phase 0 - Scaffold & Environment

Date: 2026-06-18

Built:

- Proposed and implemented the repository layout: `src/`, `configs/`, `results/`, `paper/`, `figures/`, `tests/`, and `README.md`.
- Created a YAML-driven harness skeleton with run-id keyed output directories and JSONL structured logging.
- Installed and pinned the Phase 0 Python stack in `.venv`, including `liboqs-python==0.15.0`.
- Built native `liboqs==0.15.0` into the repo-local `.local/oqs` path.
- Added environment capture for CPU/RAM/OS/Python/library versions/OpenSSL/git commit, writing both per-run JSON and `paper/ENVIRONMENT.md`.
- Added OQS mechanism discovery that writes `paper/oqs_mechanisms.csv` and `paper/oqs_mechanisms.json`.

Headline Phase 0 verification:

- `liboqs`: 0.15.0.
- `oqs-python`: 0.15.0.
- Enabled KEM mechanisms: 41.
- Enabled signature mechanisms: 221.
- Required KEM mechanisms present: `ML-KEM-512`, `ML-KEM-768`, `ML-KEM-1024`.
- Required signature mechanisms present: `ML-DSA-44`, `ML-DSA-65`, `ML-DSA-87`.

Tests:

- `OQS_INSTALL_PATH=/Users/firdous/Documents/PQC-XR-Healthcare/.local/oqs PATH=/Users/firdous/Documents/PQC-XR-Healthcare/.venv/bin:$PATH .venv/bin/python -m pytest`
- Result: 1 passed.

Paper artifacts produced:

- `paper/ENVIRONMENT.md`
- `paper/environment.csv`
- `paper/environment.tex`
- `paper/oqs_mechanisms.csv`
- `paper/oqs_mechanisms.json`
- `paper/captions.md`

Open issues:

- The display/tracking latency constant is configurable and explicitly not measured. The current config includes a citation placeholder that must be verified during the manuscript citation pass before submission.
- CPU pinning is configured but not implemented yet; later timing phases must attempt pinning where the OS permits and record failures/caveats.
- No timing benchmarks have been written or run yet; Phase 1 must add correctness tests before primitive timing.

## Phase 1 - Crypto Microbenchmark

Date: 2026-06-18

Built:

- Added correctness tests before timing for ML-KEM encapsulation/decapsulation, ML-DSA sign/verify with tamper-fail, X25519 shared-secret agreement, and Ed25519 sign/verify with tamper-fail.
- Added a Phase 1 `microbench` CLI command that measures ML-KEM keygen/encaps/decaps, ML-DSA keygen/sign/verify, X25519 keygen/exchange, and Ed25519 keygen/sign/verify.
- Recorded public-key, secret-key, ciphertext, shared-secret, and signature sizes where applicable.
- Persisted aggregate statistics and raw per-iteration timing samples.
- Generated paper-ready CSV, LaTeX, Markdown results, and a vector PDF primitive-cost figure.

Headline Phase 1 verification:

- Timed samples: N=1000 per operation after 100 discarded warmup iterations.
- Aggregate primitive rows: 23.
- Raw timing samples retained: 23,000.
- ML-KEM-768 encaps p99: 0.017543 ms; decaps p99: 0.019797 ms.
- ML-DSA-65 sign p99: 0.440459 ms with CV=0.6105, showing the expected high signing variance.
- Highest p99 observed in this Phase 1 run: ML-DSA-87 sign at 0.509475 ms.
- Classical baselines: X25519 exchange p99 0.162373 ms; Ed25519 sign p99 0.080626 ms; Ed25519 verify p99 0.173337 ms.

Tests:

- `OQS_INSTALL_PATH=/Users/firdous/Documents/PQC-XR-Healthcare/.local/oqs PATH=/Users/firdous/Documents/PQC-XR-Healthcare/.venv/bin:$PATH .venv/bin/python -m pytest`
- Result: 9 passed.

Paper artifacts produced:

- `paper/microbench_primitives.csv`
- `paper/microbench_raw_samples.csv`
- `paper/microbench_primitives.tex`
- `paper/primitive_cost_figure_data.csv`
- `paper/primitive_costs.pdf`
- `figures/primitive_costs.pdf`
- `paper/RESULTS.md`

Open issues:

- CPU pinning was not requested in the default config, so the run records `cpu_pin_status=not_requested`.
- RSA-2048 was not included because it is optional in the study design; the Phase 1 classical baseline currently covers X25519 and Ed25519.
- These are primitive-level costs only. Phase 2 must compose them into handshake and per-frame secure-channel paths before making any XR budget verdict.
