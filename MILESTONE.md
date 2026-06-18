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

## Phase 2a - Synthetic XR-Session Workload Generator

Date: 2026-06-18

Built:

- Added a seed-driven synthetic XR workload stream API yielding `(class, payload, scheduled_time)` messages.
- Implemented structured payload generation for pose tracking, interaction events, twin asset deltas, optional imaging payloads, and session authentication messages.
- Added deterministic bounded size models and arrivals from YAML parameters: periodic frame-cadence pose packets, Poisson interaction events, periodic bounded-lognormal twin deltas, optional imaging payloads, and scheduled authentication/reauthentication.
- Wrote only seed, parameters, aggregate manifest, and paper description artifacts; generated payload bytes are not stored.
- Added determinism tests comparing message class, scheduled time, payload size, and payload SHA-256 hash across repeated generation with the same seed.

Headline Phase 2a manifest:

- Seed: 20260617.
- Session length: 600.00 s.
- Refresh rate: 90 Hz.
- Total messages: 56,018.
- Total bytes: 18,735,998.
- Pose tracking: 54,000 messages, 3,456,000 bytes.
- Interaction events: 1,897 messages, 552,175 bytes.
- Twin asset deltas: 119 messages, 14,726,799 bytes.
- Session auth: 2 messages, 1,024 bytes.

Tests:

- `OQS_INSTALL_PATH=/Users/firdous/Documents/PQC-XR-Healthcare/.local/oqs PATH=/Users/firdous/Documents/PQC-XR-Healthcare/.venv/bin:$PATH .venv/bin/python -m pytest`
- Result: 12 passed.

Paper artifacts produced:

- `paper/WORKLOAD_MANIFEST.json`
- `paper/WORKLOAD_MANIFEST.csv`
- `paper/WORKLOAD_MANIFEST.tex`
- `paper/WORKLOAD.md`

Open issues:

- Citation placeholders remain in `paper/WORKLOAD.md` and the YAML config; they must be replaced during the manuscript citation pass.
- Imaging payloads are implemented but disabled in the default manifest to keep the Phase 2a baseline focused on pose, interaction, twin-delta, and auth traffic.
- Phase 2 must consume this stream API directly for secure-channel and per-frame crypto measurements.

## Phase 2 - Secure Channel & Per-Frame Crypto Model

Date: 2026-06-18

Built:

- Added a composed secure-channel benchmark for `classical`, `pqc`, and `hybrid` conditions across `L1_L2`, `L3`, and `L5`.
- Modeled session establishment as ephemeral key exchange plus signature authentication, with long-term signing keys generated outside the timed region.
- Used X25519+Ed25519 for classical, ML-KEM+ML-DSA for PQC, and X25519+ML-KEM+ML-DSA for hybrid.
- Consumed the Phase 2a workload stream directly for AES-GCM data protection; no new payloads are invented in the secure-channel path.
- Recorded handshake tail statistics and per-message AES-GCM encrypt/decrypt/round-trip statistics, including raw per-message samples and byte overhead.
- Kept per-message signing disabled in the default config; byte overhead is therefore nonce plus GCM tag.

Headline Phase 2 results:

- Handshake timing samples: N=1000 per condition/security level after 100 discarded warmup handshakes.
- Per-message AEAD samples: N=56,018 workload messages per condition/security level.
- PQC L3 handshake: p50=0.208251 ms, p95=0.406346 ms, p99=0.482464 ms; handshake bytes=5,581.
- Hybrid L3 handshake: p50=0.610375 ms, p95=0.835394 ms, p99=0.974322 ms; handshake bytes=5,645.
- Highest handshake p99 observed: hybrid L5 at 1.023658 ms; handshake bytes=7,827.
- Maximum AES-GCM workload round-trip p99 observed: 0.002583 ms over 56,018 messages.
- Per-message byte overhead with default AES-GCM mode: 28.00 B/message.

Tests:

- `OQS_INSTALL_PATH=/Users/firdous/Documents/PQC-XR-Healthcare/.local/oqs PATH=/Users/firdous/Documents/PQC-XR-Healthcare/.venv/bin:$PATH .venv/bin/python -m pytest`
- Result: 17 passed.

Paper artifacts produced:

- `paper/handshake_costs.csv`
- `paper/handshake_costs.tex`
- `paper/per_frame_crypto_costs.csv`
- `paper/per_frame_crypto_costs.tex`
- `paper/per_frame_crypto_raw_samples.csv`
- `paper/RESULTS.md`

Open issues:

- Optional per-message signing is implemented as a configuration path but remains disabled in the default Phase 2 run.
- The OpenSSL 3.x + oqs-provider TLS 1.3 empirical anchor remains optional and was not run in this phase.
- These are measured channel-processing costs only; Phase 3 must combine them with configurable display/tracking, render, and network models before any 20 ms budget verdict.

## Phase 3 - Simulated XR Session Loop & Budget Model

Date: 2026-06-18

Built:

- Added a simulated XR session budget model that aggregates measured Phase 2 per-message crypto samples into frame ticks.
- Added configurable refresh-rate, render-time, and network-profile models.
- Computed `modeled_motion_to_photon_ms = display_tracking_const + render_time_model + network_latency + measured_crypto_overhead`.
- Flagged every frame over/under the 20 ms threshold and wrote per-frame traces plus aggregate over-budget rates.
- Generated CDF data and a vector PDF latency CDF figure sized for IEEE single-column use.
- Preserved the absolute/relative framing: outputs say modeled motion-to-photon and explicitly do not claim physical headset latency measurement.

Headline Phase 3 results:

- Default Phase 3 run: 90 Hz, `edge_stress` network profile, 54,000 frames per condition/security level.
- Frame trace rows: 486,000.
- Summary rows: 9.
- The configured stress profile centers the non-crypto path near the 20 ms threshold, so over-budget rates are about 50.18% for all crypto conditions.
- Highest modeled p99: PQC L5 at 23.312 ms.
- Highest crypto-overhead p99 after per-frame aggregation: 0.004375 ms.
- PQC L3 modeled p50/p99: 20.006 ms / 23.311 ms, over-budget 50.185%.
- Hybrid L3 modeled p50/p99: 20.006 ms / 23.311 ms, over-budget 50.183%.

Tests:

- `OQS_INSTALL_PATH=/Users/firdous/Documents/PQC-XR-Healthcare/.local/oqs PATH=/Users/firdous/Documents/PQC-XR-Healthcare/.venv/bin:$PATH .venv/bin/python -m pytest`
- Result: 19 passed.

Paper artifacts produced:

- `paper/frame_latency_traces.csv`
- `paper/over_budget_rates.csv`
- `paper/over_budget_rates.tex`
- `paper/latency_cdf_data.csv`
- `paper/latency_cdf.pdf`
- `figures/latency_cdf.pdf`
- `paper/RESULTS.md`

Open issues:

- The default `edge_stress` profile is intentionally near the 20 ms boundary and should be treated as a sensitivity/stress case, not a universal network assumption.
- Phase 4 must expand this into the full condition x security level x refresh rate x network profile matrix with repeated sessions.
- Citation placeholders remain for render/network model defaults and the display/tracking constant.

## Phase 4 - Experiment Matrix & Runner

Date: 2026-06-18

Built:

- Added a `matrix` CLI command that repeats the Phase 3 budget model across the configured `condition x security_level x refresh_rate x network_profile` matrix.
- Enforced the Phase 4 scale rule of at least 30 sessions per matrix cell.
- Logged deterministic per-session seeds and wrote a session-summary CSV, aggregate CSV/LaTeX table, coverage CSV/LaTeX table, and Markdown matrix summary.
- Streamed raw per-frame traces to a compressed run-directory CSV so the full frame-level dataset is retained without committing a very large paper artifact.
- Added `scripts/aggregate_phase4.py` to rebuild aggregate and coverage tables from a Phase 4 session-summary run artifact.

Headline Phase 4 results:

- Default Phase 4 run id: `pqcxr-matrix-20260618T160701Z-5818c99d`.
- Configured sweep: 3 channel conditions x 3 security levels x 1 refresh rate (`90 Hz`) x 1 network profile (`edge_stress`) = 9 cells.
- Sessions: 270 total, with 30 ten-minute sessions per cell.
- Frames: 14,580,000 total, with 1,620,000 frames per cell.
- Workload messages processed: 15,124,860 total.
- Workload payload bytes processed: 5,058,719,460 total.
- Over-budget range across aggregate cells: 49.940% to 50.060%.
- Highest modeled p99 cell: PQC L5 at 90 Hz/`edge_stress`, p99=23.297 ms.
- Highest per-frame crypto-overhead p99 in the matrix: PQC L5, p99=0.004375 ms.
- Raw per-frame trace retained at `results/pqcxr-matrix-20260618T160701Z-5818c99d/experiment_matrix_frame_traces.csv.gz` (380 MB compressed).

Tests:

- `OQS_INSTALL_PATH=/Users/firdous/Documents/PQC-XR-Healthcare/.local/oqs PATH=/Users/firdous/Documents/PQC-XR-Healthcare/.venv/bin:$PATH .venv/bin/python -m pytest`
- Result: 20 passed.
- `OQS_INSTALL_PATH=/Users/firdous/Documents/PQC-XR-Healthcare/.local/oqs PATH=/Users/firdous/Documents/PQC-XR-Healthcare/.venv/bin:$PATH .venv/bin/python scripts/aggregate_phase4.py results/pqcxr-matrix-20260618T160701Z-5818c99d --out-dir results/pqcxr-matrix-20260618T160701Z-5818c99d`
- Result: completed successfully.

Paper artifacts produced:

- `paper/experiment_matrix_session_summary.csv`
- `paper/experiment_matrix_aggregate.csv`
- `paper/experiment_matrix_aggregate.tex`
- `paper/experiment_matrix_coverage.csv`
- `paper/experiment_matrix_coverage.tex`
- `paper/EXPERIMENT_MATRIX.md`
- `paper/RESULTS.md`

Open issues:

- The default Phase 4 config runs a compact 90 Hz/`edge_stress` matrix to keep the checkpoint artifact size manageable; the runner is config-driven and can expand to 72/90/120 Hz and additional network profiles for Phase 5/6.
- The large raw frame trace is retained in the run directory and not copied into `paper/`; aggregate paper artifacts in `paper/` remain small and directly input-ready.
- Citation placeholders remain for render/network model defaults and the display/tracking constant.

## Phase 5 - Analysis & IEEE-Ready Figures and Tables

Date: 2026-06-18

Built:

- Added a derived-analysis CLI command that reads prior phase CSV outputs and writes the Phase 5 paper artifacts without taking new timing measurements.
- Built the master results table joining handshake cost, recurring per-frame crypto overhead, per-message byte overhead, modeled motion-to-photon budget values, over-budget percentage, and verdict.
- Generated figure data CSVs and IEEE-sized vector PDFs for modeled latency CDF, latency tails, crypto overhead by security level, over-budget heatmap, and payload/byte-overhead comparison.
- Updated `paper/captions.md` with self-contained captions for the new figures.
- Updated `paper/RESULTS.md` with drop-in Phase 5 headline sentences.

Headline Phase 5 results:

- Default Phase 5 run id: `pqcxr-analysis-20260618T161907Z-f31fcfe9`.
- Master table rows: 9, covering 3 channel conditions and 3 security levels.
- Highest handshake p99: hybrid L5 at 1.023658 ms (N=1000 handshakes, 7,827 bytes).
- Highest recurring per-frame crypto p99: PQC L5 at 0.004375 ms (N=1,620,000 frames), equal to 0.0219% of the 20.0 ms budget.
- L3 modeled p99 values: classical 23.294 ms, PQC 23.293 ms, hybrid 23.293 ms.
- L3 per-frame crypto p99 values: classical 0.003666 ms, PQC 0.003542 ms, hybrid 0.003625 ms.
- Over-budget range across master rows: 49.940% to 50.060% under the configured near-threshold `edge_stress` profile.
- Largest modeled p99 row: PQC L5 at 90 Hz/`edge_stress`, p99=23.297 ms.

Tests:

- `OQS_INSTALL_PATH=/Users/firdous/Documents/PQC-XR-Healthcare/.local/oqs PATH=/Users/firdous/Documents/PQC-XR-Healthcare/.venv/bin:$PATH .venv/bin/python -m pytest`
- Result: 22 passed.

Paper artifacts produced:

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
- `figures/latency_cdf_phase5.pdf`
- `figures/latency_tail_plot.pdf`
- `figures/crypto_overhead_by_level.pdf`
- `figures/over_budget_heatmap.pdf`
- `figures/payload_byte_overhead.pdf`
- `paper/captions.md`
- `paper/RESULTS.md`

Open issues:

- The over-budget heatmap currently has one refresh-rate column because the committed default Phase 4 matrix uses only 90 Hz; the plotting path is ready for 72/90/120 Hz once the config is expanded.
- Figure captions still contain citation-sensitive wording placeholders indirectly through the workload/render/network model descriptions; Phase 6 must finalize validity and reproducibility documentation.
- Phase 5 remains a derived analysis over the current hardware/platform run. Absolute modeled latency values are platform/config dependent; relative cryptographic overhead is the intended robust claim.

## Phase 6 - Reproducibility & Validity Docs

Date: 2026-06-18

Built:

- Added `scripts/reproduce_paper.py` as the one-command reproduction driver for the current measured CSV artifacts and for full empirical reruns via `--full-rerun`.
- Updated `README.md` with quick reproduction, full-rerun instructions, phase commands, and a map of paper artifacts.
- Finalized `paper/WORKLOAD.md` through the workload generator so reruns preserve the expanded taxonomy, seed/regeneration note, per-class parameters, citation placeholders, and validity statement.
- Added `paper/THREATS_TO_VALIDITY.md` covering software-only emulation, no physical headset/display/tracking measurement, single-platform timing, workload-model limits, render/network model limits, cryptographic-stack scope, and the relative-overhead claim.
- Re-ran the default reproduction path from the script to confirm the repository regenerates the paper-facing deterministic artifacts from current measured crypto CSV inputs.

Reproduction confirmation:

- Command: `OQS_INSTALL_PATH=/Users/firdous/Documents/PQC-XR-Healthcare/.local/oqs PATH=/Users/firdous/Documents/PQC-XR-Healthcare/.venv/bin:$PATH .venv/bin/python scripts/reproduce_paper.py --config configs/default.yaml`
- Tests inside reproduction: 22 passed.
- Workload rerun id: `pqcxr-workload-20260618T162722Z-6f76e2da`.
- XR-session rerun id: `pqcxr-xr-session-20260618T162723Z-8458ba2a`.
- Matrix rerun id: `pqcxr-matrix-20260618T162727Z-15fc6ff3`.
- Analysis rerun id: `pqcxr-analysis-20260618T162854Z-c1278d5c`.
- Regenerated matrix coverage: 9 cells, 270 sessions, 14,580,000 frames.
- Regenerated workload manifest: 56,018 messages and 18,735,998 bytes from seed `20260617`.
- Regenerated master table: 9 rows; over-budget range 49.940% to 50.060%; maximum recurring per-frame crypto p99 remains PQC L5 at 0.004375 ms.

Paper artifacts produced or finalized:

- `paper/WORKLOAD.md`
- `paper/WORKLOAD_MANIFEST.json`
- `paper/THREATS_TO_VALIDITY.md`
- `paper/ENVIRONMENT.md`
- `paper/RESULTS.md`
- `paper/EXPERIMENT_MATRIX.md`
- regenerated Phase 3/5 vector PDFs in `paper/` and `figures/`
- `README.md`

Open issues:

- Citation placeholders remain intentionally visible for workload, render, network, and display/tracking assumptions; they must be replaced during manuscript citation finalization.
- The optional OpenSSL 3.x plus oqs-provider TLS 1.3 handshake anchor remains documented as optional and was not run in the committed artifact set.
- The default committed matrix remains compact at 90 Hz/`edge_stress`; additional refresh/network profiles can be enabled in YAML for a broader sensitivity sweep.
