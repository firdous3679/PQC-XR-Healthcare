# Phase 4 Experiment Matrix

The matrix runner repeats the modeled XR session budget calculation with logged seeds. It uses measured Phase 2 crypto samples and does not claim physical headset motion-to-photon measurement.

- Matrix cells: 9
- Total sessions: 270
- Total frames: 14580000
- Total workload messages processed: 15124860
- Raw per-frame trace: `/Users/firdous/Documents/PQC-XR-Healthcare/results/pqcxr-matrix-20260618T160701Z-5818c99d/experiment_matrix_frame_traces.csv.gz`

| Condition | Level | Hz | Network | Sessions | Frames | Over-budget % | Verdict |
|---|---|---:|---|---:|---:|---:|---|
| classical | L1_L2 | 90 | edge_stress | 30 | 1620000 | 50.037 | over_20ms |
| classical | L3 | 90 | edge_stress | 30 | 1620000 | 49.978 | over_20ms |
| classical | L5 | 90 | edge_stress | 30 | 1620000 | 50.027 | over_20ms |
| hybrid | L1_L2 | 90 | edge_stress | 30 | 1620000 | 50.060 | over_20ms |
| hybrid | L3 | 90 | edge_stress | 30 | 1620000 | 50.029 | over_20ms |
| hybrid | L5 | 90 | edge_stress | 30 | 1620000 | 49.940 | over_20ms |
| pqc | L1_L2 | 90 | edge_stress | 30 | 1620000 | 49.985 | over_20ms |
| pqc | L3 | 90 | edge_stress | 30 | 1620000 | 49.962 | over_20ms |
| pqc | L5 | 90 | edge_stress | 30 | 1620000 | 50.035 | over_20ms |
