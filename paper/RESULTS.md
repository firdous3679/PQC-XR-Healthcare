# Results

## Phase 1 Primitive Microbenchmark

All Phase 1 timing values are empirical per-operation primitive costs measured with `time.perf_counter_ns`; they are not physical headset motion-to-photon measurements.

- X25519 exchange: p50=0.127104 ms, p95=0.148712 ms, p99=0.162373 ms (N=1000, mean=0.129967 ms, std=0.011613 ms, CV=0.0894).
- X25519 keygen: p50=0.066792 ms, p95=0.076171 ms, p99=0.084296 ms (N=1000, mean=0.066248 ms, std=0.006489 ms, CV=0.0979).
- Ed25519 keygen: p50=0.065000 ms, p95=0.076960 ms, p99=0.087778 ms (N=1000, mean=0.066298 ms, std=0.008016 ms, CV=0.1209).
- Ed25519 sign: p50=0.065833 ms, p95=0.074504 ms, p99=0.080626 ms (N=1000, mean=0.064750 ms, std=0.004930 ms, CV=0.0761).
- Ed25519 verify: p50=0.146250 ms, p95=0.160627 ms, p99=0.173337 ms (N=1000, mean=0.145064 ms, std=0.008799 ms, CV=0.0607).
- ML-KEM-1024 decaps: p50=0.021042 ms, p95=0.023585 ms, p99=0.028966 ms (N=1000, mean=0.021005 ms, std=0.001740 ms, CV=0.0829).
- ML-KEM-1024 encaps: p50=0.019416 ms, p95=0.021963 ms, p99=0.025088 ms (N=1000, mean=0.019340 ms, std=0.001648 ms, CV=0.0852).
- ML-KEM-1024 keygen: p50=0.021750 ms, p95=0.023804 ms, p99=0.029459 ms (N=1000, mean=0.021592 ms, std=0.001735 ms, CV=0.0804).
- ML-KEM-512 decaps: p50=0.009667 ms, p95=0.010041 ms, p99=0.012625 ms (N=1000, mean=0.009510 ms, std=0.000966 ms, CV=0.1016).
- ML-KEM-512 encaps: p50=0.009000 ms, p95=0.009333 ms, p99=0.011917 ms (N=1000, mean=0.009002 ms, std=0.000866 ms, CV=0.0962).
- ML-KEM-512 keygen: p50=0.008875 ms, p95=0.009500 ms, p99=0.011550 ms (N=1000, mean=0.008979 ms, std=0.000835 ms, CV=0.0929).
- ML-KEM-768 decaps: p50=0.014458 ms, p95=0.016048 ms, p99=0.019797 ms (N=1000, mean=0.014297 ms, std=0.001339 ms, CV=0.0937).
- ML-KEM-768 encaps: p50=0.012584 ms, p95=0.013959 ms, p99=0.017543 ms (N=1000, mean=0.013125 ms, std=0.001859 ms, CV=0.1417).
- ML-KEM-768 keygen: p50=0.014375 ms, p95=0.015375 ms, p99=0.020379 ms (N=1000, mean=0.014256 ms, std=0.001347 ms, CV=0.0945).
- ML-DSA-44 keygen: p50=0.025958 ms, p95=0.027669 ms, p99=0.033836 ms (N=1000, mean=0.025639 ms, std=0.002399 ms, CV=0.0936).
- ML-DSA-44 sign: p50=0.076271 ms, p95=0.198879 ms, p99=0.271591 ms (N=1000, mean=0.092891 ms, std=0.056219 ms, CV=0.6052).
- ML-DSA-44 verify: p50=0.027125 ms, p95=0.029673 ms, p99=0.034667 ms (N=1000, mean=0.027109 ms, std=0.001758 ms, CV=0.0649).
- ML-DSA-65 keygen: p50=0.052229 ms, p95=0.060083 ms, p99=0.065834 ms (N=1000, mean=0.052258 ms, std=0.004307 ms, CV=0.0824).
- ML-DSA-65 sign: p50=0.116584 ms, p95=0.323607 ms, p99=0.440459 ms (N=1000, mean=0.146362 ms, std=0.089351 ms, CV=0.6105).
- ML-DSA-65 verify: p50=0.043208 ms, p95=0.050762 ms, p99=0.060351 ms (N=1000, mean=0.043720 ms, std=0.005869 ms, CV=0.1342).
- ML-DSA-87 keygen: p50=0.070375 ms, p95=0.079083 ms, p99=0.098726 ms (N=1000, mean=0.069982 ms, std=0.007002 ms, CV=0.1000).
- ML-DSA-87 sign: p50=0.157938 ms, p95=0.373381 ms, p99=0.509475 ms (N=1000, mean=0.187800 ms, std=0.097411 ms, CV=0.5187).
- ML-DSA-87 verify: p50=0.070375 ms, p95=0.079837 ms, p99=0.087860 ms (N=1000, mean=0.070327 ms, std=0.005897 ms, CV=0.0838).

## Phase 2 Secure Channel

Phase 2 composes session-establishment and AEAD data-protection paths over the Phase 2a synthetic workload. These values remain cryptographic/channel-processing costs only; they are not physical headset motion-to-photon measurements.

- classical L1_L2 handshake: p50=0.596062 ms, p95=0.745850 ms, p99=0.814161 ms (N=1000, handshake bytes=128).
- classical L3 handshake: p50=0.604187 ms, p95=0.641302 ms, p99=0.664611 ms (N=1000, handshake bytes=128).
- classical L5 handshake: p50=0.604291 ms, p95=0.642683 ms, p99=0.665127 ms (N=1000, handshake bytes=128).
- hybrid L1_L2 handshake: p50=0.532208 ms, p95=0.690588 ms, p99=0.786182 ms (N=1000, handshake bytes=4052).
- hybrid L3 handshake: p50=0.610375 ms, p95=0.835394 ms, p99=0.974322 ms (N=1000, handshake bytes=5645).
- hybrid L5 handshake: p50=0.701105 ms, p95=0.890554 ms, p99=1.023657 ms (N=1000, handshake bytes=7827).
- pqc L1_L2 handshake: p50=0.140458 ms, p95=0.266968 ms, p99=0.353215 ms (N=1000, handshake bytes=3988).
- pqc L3 handshake: p50=0.208251 ms, p95=0.406346 ms, p99=0.482464 ms (N=1000, handshake bytes=5581).
- pqc L5 handshake: p50=0.308729 ms, p95=0.542166 ms, p99=0.696091 ms (N=1000, handshake bytes=7763).

- classical L1_L2 AEAD over workload: round-trip p50=0.001292 ms, p95=0.001625 ms, p99=0.002125 ms (N=56018 messages, overhead=28.00 B/message).
- classical L3 AEAD over workload: round-trip p50=0.001334 ms, p95=0.001625 ms, p99=0.002083 ms (N=56018 messages, overhead=28.00 B/message).
- classical L5 AEAD over workload: round-trip p50=0.001333 ms, p95=0.001542 ms, p99=0.002000 ms (N=56018 messages, overhead=28.00 B/message).
- hybrid L1_L2 AEAD over workload: round-trip p50=0.001334 ms, p95=0.001667 ms, p99=0.002084 ms (N=56018 messages, overhead=28.00 B/message).
- hybrid L3 AEAD over workload: round-trip p50=0.001375 ms, p95=0.001584 ms, p99=0.002042 ms (N=56018 messages, overhead=28.00 B/message).
- hybrid L5 AEAD over workload: round-trip p50=0.001333 ms, p95=0.001542 ms, p99=0.002041 ms (N=56018 messages, overhead=28.00 B/message).
- pqc L1_L2 AEAD over workload: round-trip p50=0.001333 ms, p95=0.001542 ms, p99=0.002042 ms (N=56018 messages, overhead=28.00 B/message).
- pqc L3 AEAD over workload: round-trip p50=0.001292 ms, p95=0.001542 ms, p99=0.002000 ms (N=56018 messages, overhead=28.00 B/message).
- pqc L5 AEAD over workload: round-trip p50=0.001333 ms, p95=0.001750 ms, p99=0.002583 ms (N=56018 messages, overhead=28.00 B/message).

## Phase 3 XR Session Budget Model

Phase 3 reports modeled motion-to-photon budget values from configurable display/tracking, render, and network terms plus measured Phase 2 crypto overhead. These are not measured physical headset motion-to-photon latencies.

- classical L1_L2 at 90 Hz/edge_stress: modeled p50=20.006 ms, p99=23.311 ms, crypto p99=0.003750 ms, over-budget=50.180% (N=54000 frames, threshold=20.0 ms, verdict=over_20ms).
- classical L3 at 90 Hz/edge_stress: modeled p50=20.006 ms, p99=23.311 ms, crypto p99=0.003666 ms, over-budget=50.180% (N=54000 frames, threshold=20.0 ms, verdict=over_20ms).
- classical L5 at 90 Hz/edge_stress: modeled p50=20.006 ms, p99=23.311 ms, crypto p99=0.003542 ms, over-budget=50.181% (N=54000 frames, threshold=20.0 ms, verdict=over_20ms).
- hybrid L1_L2 at 90 Hz/edge_stress: modeled p50=20.006 ms, p99=23.311 ms, crypto p99=0.003667 ms, over-budget=50.181% (N=54000 frames, threshold=20.0 ms, verdict=over_20ms).
- hybrid L3 at 90 Hz/edge_stress: modeled p50=20.006 ms, p99=23.311 ms, crypto p99=0.003625 ms, over-budget=50.183% (N=54000 frames, threshold=20.0 ms, verdict=over_20ms).
- hybrid L5 at 90 Hz/edge_stress: modeled p50=20.006 ms, p99=23.311 ms, crypto p99=0.003583 ms, over-budget=50.183% (N=54000 frames, threshold=20.0 ms, verdict=over_20ms).
- pqc L1_L2 at 90 Hz/edge_stress: modeled p50=20.006 ms, p99=23.311 ms, crypto p99=0.003583 ms, over-budget=50.181% (N=54000 frames, threshold=20.0 ms, verdict=over_20ms).
- pqc L3 at 90 Hz/edge_stress: modeled p50=20.006 ms, p99=23.311 ms, crypto p99=0.003542 ms, over-budget=50.185% (N=54000 frames, threshold=20.0 ms, verdict=over_20ms).
- pqc L5 at 90 Hz/edge_stress: modeled p50=20.006 ms, p99=23.312 ms, crypto p99=0.004375 ms, over-budget=50.185% (N=54000 frames, threshold=20.0 ms, verdict=over_20ms).

## Phase 4 Experiment Matrix

Phase 4 repeats the modeled XR budget calculation across the configured condition/security/refresh/network matrix with logged session seeds. Values remain modeled budget outputs, not measured physical headset motion-to-photon latencies.

- Matrix coverage: 9 cells, 270 sessions, 14580000 frames, and 15124860 workload messages processed.
- Over-budget range across aggregate cells: 49.940% to 50.060%.
- Highest modeled p99 cell: pqc L5 at 90 Hz/edge_stress with p99=23.297 ms.

## Phase 5 IEEE-Ready Analysis

Phase 5 derives the master table and figures from prior empirical CSV outputs. No new timing measurements are introduced in this phase.

- Master table coverage: 9 rows across 3 channel conditions and 3 security levels.
- Highest handshake p99: hybrid L5 at 1.023658 ms (N=1000 handshakes, 7827 bytes).
- Highest recurring per-frame crypto p99: pqc L5 at 0.004375 ms (N=1620000 frames), which is 0.0219% of the 20.0 ms budget.
- L3 modeled p99 values: classical=23.294 ms, PQC=23.293 ms, hybrid=23.293 ms.
- L3 per-frame crypto p99 values: classical=0.003666 ms, PQC=0.003542 ms, hybrid=0.003625 ms.
- Over-budget range across Phase 5 master rows: 49.940% to 50.060%; the configured stress profile remains near the 20 ms threshold for all conditions.
- Largest modeled p99 row: pqc L5 at 90 Hz/edge_stress with p99=23.297 ms.
