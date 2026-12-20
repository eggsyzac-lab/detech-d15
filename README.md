# DETECH D15

[![Offline model tests](https://github.com/eggsyzac-lab/detech-d15/actions/workflows/offline.yml/badge.svg?branch=main)](https://github.com/eggsyzac-lab/detech-d15/actions/workflows/offline.yml)

**Can background AI use spare memory bandwidth without delaying the foreground?**

D15-01 is an experimental admission controller for a proposed 15 W laptop processor. This repository contains a working Python model, SystemVerilog circuit and independently checked synthetic replays. The CPU, GPU, AI engine and cooling assembly remain proposals.

**Decision on 20 December 2026 · Continue research. Withhold an overall pass.** D15 cleared all four numerical criteria against fixed 25% sharing on ten primary traces. A simpler policy tied the mixed results. The original monitor missed individual AI stalls, and simulated rail demand exceeded the target.

[Final review](reviews/FINAL.md) · [Reproduction](reviews/VALIDATION.md) · [Tests](reviews/TESTS.md) · [Counterexamples](reviews/CRITIQUE.md) · [Raw logs](results/validation/D15-raw-logs.zip) · [Inventory](reviews/INVENTORY.md)

![Paired AI credits, foreground misses and over-budget epochs by seed](figures/heldout.svg)

## What changed

| Synthetic case | Pairs meeting all four numerical gates | Median AI gain vs fixed | Foreground misses, fixed → D15 | Median change in energy to finish |
|---|---:|---:|---:|---:|
| Mixed, 60 jobs per trace | 5/5 | +108.36% | 0 → 0 of 300 | −4.234 J |
| Render, 30 jobs per trace | 5/5 | +89.77% | 8 → 2 of 150 | −4.673 J |
| Noisy demand, separate stress test | 4/5 | +197.64% | 117 → 116 of 300 | −5.644 J |

Each comparison uses the same requests. AI counts 64 KiB credits actually served in one second. Energy includes the time each policy took to finish outstanding work. Five pairs per row give descriptive results only. [Every pair](results/validation/pairs.csv) and [all five policies](results/validation/runs.csv) are available.

* **Is the deadline term worth keeping?** Removing it preserved all four mixed outcomes. With render traffic the term avoided six late jobs relative to floor-only, while changing AI service by less than 1% on every trace.
* **What failed?** D15 exceeded 15,000 µJ in 145 primary epochs including drain. The original queue monitor missed 78 individual AI stalls in those primary D15 runs. A [separate monitor](results/monitor/README.md) now reports every detected job stall. Noisy seed 279523 missed one extra job.
* **What does the energy gain mean?** Finishing sooner shortened the time charged for background loads. A [development replay](reviews/CRITIQUE.md) keeping the laptop powered for equal time reversed the apparent saving. No device, battery or wall energy was measured.

## Reproduce locally

The [raw evidence archive](results/validation/D15-raw-logs.zip) contains 15 input traces and 75 policy logs. To verify the saved results and regenerate the chart directly, run `python -B studies/heldout.py --raw results/validation/D15-raw-logs.zip` from the repository root.

Use Python 3.11+ with no third-party Python dependencies for the model or tests. Run these commands from the repository root. The output directories below are disposable. Windows PowerShell and POSIX shells accept the same commands with `python` on PATH. Use `python3` where appropriate.

```text
python -B -m unittest discover -s tests -v
python -B -m unittest studies.test_monitor -v
python -B -m d15 verify --vectors data/controller-vectors.csv
python -B -m d15 simulate --config configs/mixed.json --seed 42 --out build/mixed
python -B studies/supervise.py --bundle build/mixed --out build/monitor
python -B -m d15 dev --seed 42 --out build/dev
python -B -m d15 sweep --seed 42 --out build/sweep
python -B validation/freeze.py
python -B validation/replay.py --keep build/validation-raw --out build/validation
python -B studies/supervise.py --raw build/validation-raw/a --out build/monitor
python -B verification/job_check.py build/validation-raw/a
```

Use a fresh path for `--keep`. The first example writes events, jobs, metrics, exact input, SVGs and a text summary. [Development](results/dev/README.md), [sweep](results/sweep/README.md) and [mixed example](results/mixed/README.md) include recorded outputs. The [frozen plan](reviews/PLAN.md) defines the tests. The original `stall` flag is queue-wide. Run the supervisor for job-level reporting.

The [first public CI run](https://github.com/eggsyzac-lab/detech-d15/actions/runs/50599918388) passed all four Windows and Ubuntu jobs with Python 3.11 and 3.14. These jobs test the software, input hashes and example replay.

For optional circuit checks run `python -B rtl/check.py`. Install Icarus Verilog and Yosys separately. Check the log for skipped tools. On the local research host all 20 supplied vectors passed, 10,325 clock edges matched and one registered transition passed bounded formal checks. [HDL evidence](results/hdl/README.md) includes synthesis counts and limits.

## Next experiment

Compare the deadline policy with floor-only and fixed share that reclaims idle bandwidth, applying the same measured power constraints to each. Split each frame into several arrivals, test finer service timing and monitor each job. Use fresh seeds. The [exploratory guard](reviews/EXPERIMENTS.md) prevented overshoots on its tested development inputs at a cost in AI service and drain time.

## Research record

* [Original overview](BLUEPRINT-README.md), [illustrated blueprint](D15-Blueprint.pdf), [controller contract](docs/CONTROLLER.md) and [engineering notes](docs/IMPLEMENTATION.md)
* [Prior work](reviews/EVIDENCE.md), [device physics and materials](reviews/PHYSICS.md), [architecture alternatives](reviews/EXPERIMENTS.md) and [thermal calculations](reviews/physics/screen.csv)
* [Team](reviews/TEAM.md), [decisions and corrections](reviews/DECISIONS.md), [independent job audit](reviews/JOB-TEST.md) and [release checklist](docs/RELEASE.md)

**Public research prototype.** No project license has been selected. Compatibility with Windows, games, rendering tools or inference runtimes is untested for D15. Credits do not establish frame rates or tokens per second.
