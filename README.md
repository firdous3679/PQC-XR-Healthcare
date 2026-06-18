# PQC XR Healthcare Measurement Harness

Reproducible measurement harness for:

> Quantum-Safe Without the Nausea: Measuring Post-Quantum Cryptography Overhead Against the Motion-to-Photon Budget in XR Medical Training

This repository is organized as a systems/networking measurement harness. It emulates an XR medical-training session in software and measures cryptographic, transport, compute, and modeled budget effects without claiming to measure physical headset motion-to-photon latency.

## Repository Layout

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

## Quick Reproduction

Create or refresh the Python environment first:

```bash
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python -m pip install -e .
```

Regenerate paper tables and figures from the current measured CSV artifacts:

```bash
OQS_INSTALL_PATH="$(pwd)/.local/oqs" PATH="$(pwd)/.venv/bin:$PATH" \
  .venv/bin/python scripts/reproduce_paper.py --config configs/default.yaml
```

This command runs tests, regenerates the workload manifest, reruns the deterministic XR budget/matrix simulations from the existing measured crypto raw samples, and rebuilds the Phase 5 master table and figures. It does not rerun primitive or secure-channel timing.

Full empirical rerun from scratch:

```bash
OQS_INSTALL_PATH="$(pwd)/.local/oqs" PATH="$(pwd)/.venv/bin:$PATH" \
  .venv/bin/python scripts/reproduce_paper.py --config configs/default.yaml --full-rerun
```

The full rerun executes tests, mechanism discovery, primitive microbenchmarks, workload generation, secure-channel timing, XR budget simulation, experiment matrix, and Phase 5 analysis. Because it repeats empirical timing, the resulting latency values can differ from the committed baseline on a busy or thermally different machine.

## Phase Commands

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

Run the Phase 4 repeated experiment matrix:

```bash
OQS_INSTALL_PATH="$(pwd)/.local/oqs" PATH="$(pwd)/.venv/bin:$PATH" \
  .venv/bin/python -m pqcxr_harness matrix --config configs/default.yaml
```

The default Phase 4 config repeats the configured `condition x security_level x refresh_rate x network_profile` cells for 30 ten-minute sessions each. It writes paper-ready aggregate outputs to `paper/` and stores the large compressed raw per-frame trace in the run directory.

Generated Phase 4 paper artifacts:

- `paper/experiment_matrix_session_summary.csv`
- `paper/experiment_matrix_aggregate.csv`
- `paper/experiment_matrix_aggregate.tex`
- `paper/experiment_matrix_coverage.csv`
- `paper/experiment_matrix_coverage.tex`
- `paper/EXPERIMENT_MATRIX.md`
- `paper/RESULTS.md`

Re-aggregate a Phase 4 run from its session summaries:

```bash
OQS_INSTALL_PATH="$(pwd)/.local/oqs" PATH="$(pwd)/.venv/bin:$PATH" \
  .venv/bin/python scripts/aggregate_phase4.py results/<phase4-run-id>
```

Run Phase 5 derived analysis, master table, and paper figures:

```bash
OQS_INSTALL_PATH="$(pwd)/.local/oqs" PATH="$(pwd)/.venv/bin:$PATH" \
  .venv/bin/python -m pqcxr_harness analysis --config configs/default.yaml
```

Phase 5 introduces no new timing measurements. It reads prior phase CSV outputs, joins them into the master results table, writes data files behind each figure, and emits IEEE-sized vector PDFs.

Generated Phase 5 paper artifacts:

- `paper/master_results_table.csv`
- `paper/master_results_table.tex`
- `paper/latency_cdf_phase5_data.csv`
- `paper/latency_cdf_phase5.pdf`
- `paper/latency_tail_plot_data.csv`
- `paper/latency_tail_plot.pdf`
- `paper/crypto_overhead_by_level_data.csv`
- `paper/crypto_overhead_by_level.pdf`
- `paper/over_budget_heatmap_data.csv`
- `paper/over_budget_heatmap.pdf`
- `paper/payload_byte_overhead_data.csv`
- `paper/payload_byte_overhead.pdf`
- `paper/captions.md`
- `paper/RESULTS.md`

## Paper Directory

The `paper/` directory contains the manuscript-facing artifacts:

- `ENVIRONMENT.md`, `environment.csv`, `environment.tex`: experimental setup table.
- `WORKLOAD.md`, `WORKLOAD_MANIFEST.*`: workload description, seed, parameters, and totals.
- `THREATS_TO_VALIDITY.md`: validity limits and scope of claims.
- `RESULTS.md`: drop-in headline sentences with exact values, units, N, and statistic type context.
- `*_costs.csv` and `*.tex`: primitive, handshake, per-message, and matrix tables.
- `master_results_table.csv` and `master_results_table.tex`: final Phase 5 master table.
- `*_data.csv` files beside each figure PDF: plotted data behind every figure.

## Framing Guardrail

The harness treats display and tracking latency as a configurable literature-derived constant. It does not measure physical headset motion-to-photon latency. Later phases will report modeled motion-to-photon budget outcomes as:

```text
display_tracking_const + render_time_model + network_latency + measured_crypto_overhead
```
