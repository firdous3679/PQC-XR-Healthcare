# Figure Captions

## `primitive_costs.pdf`

Per-operation primitive latency for classical and post-quantum cryptographic operations on the measurement host. Bars show p50, p95, and p99 latency in milliseconds over N=1000 timed iterations after discarding 100 warmup iterations per operation, measured with `time.perf_counter_ns`. The x-axis uses a logarithmic scale to show sub-millisecond KEM, signature, and classical baseline costs in one panel. These values are cryptographic primitive costs only and are not physical headset motion-to-photon measurements.

## `latency_cdf.pdf`

CDF of modeled motion-to-photon latency for the simulated XR session under the configured near-threshold `edge_stress` profile. The model adds a configurable display/tracking constant, simulated render time, simulated one-way network latency, and measured Phase 2 crypto overhead aggregated per frame. The vertical line marks the 20 ms budget. These curves are modeled budget values, not measured physical headset motion-to-photon latencies.
