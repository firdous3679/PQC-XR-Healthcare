# PQC XR Healthcare Measurement Harness

Reproducible measurement harness for:

> Quantum-Safe Without the Nausea: Measuring Post-Quantum Cryptography Overhead Against the Motion-to-Photon Budget in XR Medical Training

This repository is organized as a systems/networking measurement harness. It emulates an XR medical-training session in software and measures cryptographic, transport, compute, and modeled budget effects without claiming to measure physical headset motion-to-photon latency.

## Phase 0 Layout

- `src/pqcxr_harness/`: Python package for configuration, run management, OQS discovery, and environment capture.
- `configs/`: YAML experiment configuration.
- `results/`: per-run artifacts keyed by run id.
- `paper/`: paper-ready CSV/LaTeX/Markdown artifacts.
- `figures/`: future vector figures and figure data.
- `tests/`: correctness and reproducibility tests.

## Dependency Plan

Use Python 3.11+ with a project virtual environment. The current Phase 0 environment was created with Python 3.14.4 and pins the Open Quantum Safe stack to:

- `liboqs-python==0.15.0`
- repo-local native `liboqs==0.15.0`, installed under `.local/oqs`

The native library is intentionally outside git. Rebuild it by running the OQS verification command below; the binding will install `liboqs` into the configured `oqs_install_path` if it is missing.

## Phase 0 Commands

Create or refresh the environment:

```bash
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python -m pip install -e .
```

Print available mechanisms, verify required ML-KEM/ML-DSA mechanisms, and write the environment table:

```bash
OQS_INSTALL_PATH="$(pwd)/.local/oqs" PATH="$(pwd)/.venv/bin:$PATH" \
  .venv/bin/python -m pqcxr_harness mechanisms --config configs/default.yaml
```

Write only the environment artifacts:

```bash
OQS_INSTALL_PATH="$(pwd)/.local/oqs" PATH="$(pwd)/.venv/bin:$PATH" \
  .venv/bin/python -m pqcxr_harness env --config configs/default.yaml
```

Run tests:

```bash
OQS_INSTALL_PATH="$(pwd)/.local/oqs" PATH="$(pwd)/.venv/bin:$PATH" \
  .venv/bin/python -m pytest
```

Generated Phase 0 paper artifacts:

- `paper/ENVIRONMENT.md`
- `paper/oqs_mechanisms.csv`
- `paper/oqs_mechanisms.json`

Run Phase 1 primitive correctness tests and microbenchmarks:

```bash
OQS_INSTALL_PATH="$(pwd)/.local/oqs" PATH="$(pwd)/.venv/bin:$PATH" \
  .venv/bin/python -m pytest

OQS_INSTALL_PATH="$(pwd)/.local/oqs" PATH="$(pwd)/.venv/bin:$PATH" \
  .venv/bin/python -m pqcxr_harness microbench --config configs/default.yaml
```

Generated Phase 1 paper artifacts:

- `paper/microbench_primitives.csv`
- `paper/microbench_raw_samples.csv`
- `paper/microbench_primitives.tex`
- `paper/primitive_cost_figure_data.csv`
- `paper/primitive_costs.pdf`
- `paper/RESULTS.md`

Generate the Phase 2a workload manifest:

```bash
OQS_INSTALL_PATH="$(pwd)/.local/oqs" PATH="$(pwd)/.venv/bin:$PATH" \
  .venv/bin/python -m pqcxr_harness workload --config configs/default.yaml
```

Generated Phase 2a paper artifacts:

- `paper/WORKLOAD_MANIFEST.json`
- `paper/WORKLOAD_MANIFEST.csv`
- `paper/WORKLOAD_MANIFEST.tex`
- `paper/WORKLOAD.md`

Run Phase 2 secure-channel measurements:

```bash
OQS_INSTALL_PATH="$(pwd)/.local/oqs" PATH="$(pwd)/.venv/bin:$PATH" \
  .venv/bin/python -m pqcxr_harness secure-channel --config configs/default.yaml
```

Generated Phase 2 paper artifacts:

- `paper/handshake_costs.csv`
- `paper/handshake_costs.tex`
- `paper/per_frame_crypto_costs.csv`
- `paper/per_frame_crypto_costs.tex`
- `paper/per_frame_crypto_raw_samples.csv`
- `paper/RESULTS.md`

Run the Phase 3 XR session budget model:

```bash
OQS_INSTALL_PATH="$(pwd)/.local/oqs" PATH="$(pwd)/.venv/bin:$PATH" \
  .venv/bin/python -m pqcxr_harness xr-session --config configs/default.yaml
```

Generated Phase 3 paper artifacts:

- `paper/frame_latency_traces.csv`
- `paper/over_budget_rates.csv`
- `paper/over_budget_rates.tex`
- `paper/latency_cdf_data.csv`
- `paper/latency_cdf.pdf`

## Framing Guardrail

The harness treats display and tracking latency as a configurable literature-derived constant. It does not measure physical headset motion-to-photon latency. Later phases will report modeled motion-to-photon budget outcomes as:

```text
display_tracking_const + render_time_model + network_latency + measured_crypto_overhead
```
