# Reproducing D15-02

Run from the repository root with Python 3.11 or later. The replay, scoring and archive checks need only the standard library. The [RTL checks](rtl/README.md) use separate tools.

## Start with one trace

```text
python -B -m phase2 --scenario render --seed 42 --policy rolling --out build/rolling
python -B -m phase2 --scenario staged --seed 42 --policy all
```

The CLI prints one CSV row per policy. The optional output folder receives the exogenous input and complete per-policy JSON. Use a different folder for each scenario. The raw engine metrics describe job segments. The printed CSV groups foreground segments by deadline. Blank historical job clocks mean the legacy log lacks direct per-ID service, and the [audit](validation/VALIDATION.md) reconstructs it. The CLI includes all nine original policies and the separately evaluated rolling allocator.

## Verify published evidence

```text
python -B -m phase2 --check
python -B phase2/validation/freeze.py
python -B -m unittest discover -s phase2/tests -v
python -B -m phase2.evidence
python -B -m phase2.regression
python -B -m phase2.extension.study
python -B -m phase2.extension.audit
python -B -m phase2.extension.replay
python -B phase2/physics/idle.py
python -B phase2/physics/check.py
```

[Evidence verification](evidence.py) checks the archived 200 JSON files by digest and recalculates interval costs, total and peak energy, cap breaches, common-time energy, window service and completions. Add `--write` to regenerate the [figure](../figures/d15-02.svg). [Regression](regression.py) reads the phase-one archive and applies the same historical definition of a full unserved millisecond to each job. The rolling study and integrated replay check saved scores and allocations, with the [independent reader](extension/audit.py) deriving the oldest eligible service from credit histories.

## Full clean reproduction

```text
python -B phase2/validation/replay.py --keep build/replay-02 --out build/audit-02
python -B -m phase2.critique.probe
python -B -m phase2.critique.compare
```

Use a new directory for `--keep`. Two uncompressed passes occupy roughly 590 MB together. Omit that argument to release temporary raw logs afterward. The harness checks the source lock, generates 20 inputs and runs nine policies twice with independent source copies. A future-input mutation accompanies every replay. Compare the five output CSVs with [runs](../results/phase2/validation/runs.csv), [job records](../results/phase2/validation/ai_jobs.csv), [hashes](../results/phase2/validation/hashes.csv), [pairs](../results/phase2/validation/pairs.csv) and [ranges](../results/phase2/validation/ranges.csv). The ZIP contains one copy of each identical input and policy log. The [critique scripts](critique/README.md) refresh separate challenge files.

## Team and change record

The same seven roles worked in parallel waves. These are agent reviews with shared software and a common model. Independent scoring checks implementation consistency. External laboratory replication is still needed.

| Responsibility | Work and review trail |
|---|---|
| Lead | Verified the published baseline at eff56ae, specified staged bursts, locked the [plan](PLAN.md) at 7af0055, scored frames, implemented the guard RTL, integrated the follow-up replay, checked both archives and assembled the report |
| Research | [Literature, observability, fairness feasibility and power counterexamples](RESEARCH.md) |
| Physics and Materials | [112 development replays, 672 sensitivity cases](physics/README.md) and [conditional idle savings](physics/idle.md) |
| Engineering | [Controller and ledger](ENGINE.md) frozen at 365babc and [rolling correction](extension/ROLLING.md) frozen at 59b3b20 |
| Testing | [Prospective tests](tests/CASES.md), [14 software checks](TESTING.md) and [five additional rolling cases](tests/test_rolling.py) with a separate 601-dispatch reference |
| Validation | [Two clean passes and independent reconciliation](validation/VALIDATION.md) plus [32 paired follow-up checks](extension/audit.py) |
| Critique | [Prospective challenges](critique/PREREG.md), [adversarial fixtures and comparison against simpler schedulers](critique/README.md) |

The original D15-01 source, controller vectors and experiment files remain intact. The [decision record](FINAL.md) distinguishes the two frozen phases, the noisy failure and its separately tested correction. The lead checked all 19 software tests, published archive accounting and integrated follow-up allocation digests locally on CPython 3.14.6 and 3.12.16. GitHub Actions reruns the software checks on Windows and Ubuntu. Hardware synthesis and formal checks were performed locally.
