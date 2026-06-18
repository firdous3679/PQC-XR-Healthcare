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
