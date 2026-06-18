# Figure Captions

## `primitive_costs.pdf`

Per-operation primitive latency for classical and post-quantum cryptographic operations on the measurement host. Bars show p50, p95, and p99 latency in milliseconds over N=1000 timed iterations after discarding 100 warmup iterations per operation, measured with `time.perf_counter_ns`. The x-axis uses a logarithmic scale to show sub-millisecond KEM, signature, and classical baseline costs in one panel. These values are cryptographic primitive costs only and are not physical headset motion-to-photon measurements.

## `latency_cdf.pdf`

CDF of modeled motion-to-photon latency for the simulated XR session under the configured near-threshold `edge_stress` profile. The model adds a configurable display/tracking constant, simulated render time, simulated one-way network latency, and measured Phase 2 crypto overhead aggregated per frame. The vertical line marks the 20 ms budget. These curves are modeled budget values, not measured physical headset motion-to-photon latencies.

## `latency_cdf_phase5.pdf`

CDF of modeled motion-to-photon budget values using the Phase 3 per-frame trace data. The vertical line marks the 20 ms threshold. Values combine configurable display/tracking, render, and network terms with measured crypto overhead; they are not physical headset motion-to-photon measurements.

## `latency_tail_plot.pdf`

Tail summary of modeled motion-to-photon latency by channel condition and NIST security level. Bars show p50, p95, and p99 over the configured Phase 4 matrix cells; the horizontal line marks the 20 ms budget.

## `crypto_overhead_by_level.pdf`

Measured cryptographic overhead by condition and security level. The left panel reports session-establishment p99 latency over N=1000 timed handshakes; the right panel reports per-frame measured crypto p99 after aggregating Phase 2 AEAD samples onto the simulated frame cadence.

## `over_budget_heatmap.pdf`

Over-budget frame percentage for each condition, security level, and refresh-rate cell in the configured Phase 4 experiment matrix. The metric is computed against the 20 ms modeled budget threshold.

## `payload_byte_overhead.pdf`

Payload and byte-overhead comparison for one regenerated 10 minute workload session per condition/security level. Bars compare payload bytes, AEAD nonce/tag overhead bytes, and one-time handshake bytes on a logarithmic axis.
