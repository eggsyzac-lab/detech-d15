# D15-02 verification record

**Supported · 14/14 development software tests.** The Testing agent ran the command below on Windows 11 with CPython 3.14.6. All inputs were hand-built or generated using seed 42. No held-out policy run was used. The [prospective cases](tests/CASES.md) were recorded before inspecting the engine, SHA-256 `e55e7611382f309418f38d90ab7ce7eb367485df06cecf7762fa30642d6ac3e3`.

```text
python -B -m unittest discover -s phase2/tests -v
```

| Requirement | Independent witness and observation |
|---|---|
| [Issue-time accounting](tests/test_ledger.py) | Enumerated all affordable ordered foreground and AI pairs for 17,325 small supply, room, request and cost combinations. Lexicographic maxima and residual µJ matched. One credit of each costs 13 µJ. At 12 µJ only the foreground credit transferred. |
| [Hard and impossible limits](tests/test_replay.py) | At 15,000 µJ, 1,900 of 1,901 requested foreground credits transferred. A 1 W target against 4,000 µJ unavoidable demand yielded a visible 3,000 µJ excess and zero transfers under all eight new-family modes. |
| [Alert boundaries](tests/test_progress.py) | Pending jobs aged 299, 300 and 301 thirds had 0, 1 and 1 alerts. A job finishing on slice 300 stayed below the threshold. A second drought generated another alarm after real service. A single 63-credit opening left the tranche clock running. With 64 it reset. Across 304 rolling windows these traces had 304 and 6 weak windows, respectively. |
| Job versus queue | With simultaneous demand, a one-credit FIFO follower waited 303 thirds while the queue made progress. The job alarm fired at 300. Rescue served it at the end of third 97. This isolated witness cannot establish general fairness. |
| Protected recovery | Age 2 was accepted. Ages 3 and 255 and invalid data faulted. Seven cool ticks followed by interruption did not release HOLD. A hot backlog triggered both job alarms and received no service. |
| Causality and balance | Changed releases' sizes from third 473 and supply from ms 158. The first 473 slices stayed identical for candidate, priority and reclaim. Reconstructed all eight modes' staged seed-42 costs from positive allocations and per-epoch static terms. Each ledger balance and per-job conservation identity matched. |
| Frame and energy boundaries | A split frame with one credit at each of thirds 0 and 2, due at 3, finished exactly on deadline. An unfinished split frame counted once. A separate 1,291-credit job finished in the first drain epoch. Four more idle epochs added 22,000 µJ in the common-horizon sensitivity. |

**Interpretation correction.** On the split-frame witness, the engine's low-level job summary returned a p99 of one third of a millisecond. Those records describe individual segments. The frozen plan scores entire frames, so use [analysis.score](analysis.py), which returned 1 ms and one frame on this witness. The grouped result is covered by regression tests. The host-side thermal replay with an explicit extended horizon is separate from the fixed 5,500 µJ/ms idle sensitivity.

These checks cover synthetic workloads and arithmetic. They assume known current availability, immediate issue control and modeled costs. Physical sensor error, in-flight transfers, hardware arbitration latency, electrical power and thermal qualification remain unverified.
