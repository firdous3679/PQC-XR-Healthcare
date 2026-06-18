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
