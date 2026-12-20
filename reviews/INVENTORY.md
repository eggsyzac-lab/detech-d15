# Research inventory and reproduction index

**Research snapshot · 20 December 2026.** The public repository contains the original packet, the executable prototype, verification records and the compressed validation logs. The original packet describes the local phase of the study. Public release was authorized separately. No project license was selected.

## What to inspect

| Location | Contents |
|---|---|
| [Original overview](../BLUEPRINT-README.md), [source hashes](inputs.sha256) | All 19 supplied files, including the PDF, four diagrams, four data tables, seven research and release documents, instructions and master prompt. The snapshot README has a new name. |
| [Plan](PLAN.md), [team](TEAM.md), [decision log](DECISIONS.md), [final verdict](FINAL.md) | Frozen comparison, responsibilities, failures, corrections and next decision |
| [Implementation guide](../docs/IMPLEMENTATION.md), [controller](../d15/controller.py), [replay](../d15/sim.py), [generator](../d15/trace.py) | Standard-library CLI, workloads, assumptions, event schema and port map |
| [Development results](../results/dev/README.md), [sensitivity](../results/sweep/README.md), [full example](../results/mixed/README.md) | Seed 42. 85 scenario runs, 145 sweep runs and one five-policy example with editable plots. Some cases intentionally repeat. |
| [Tests](TESTS.md), [HDL evidence](../results/hdl/README.md), [job audit](JOB-TEST.md) | 18 core tests, 3 supplemental monitor tests, directed and seeded comparisons, mutation tests, digital design, testbench, assertions and tool logs |
| [Reproduction](VALIDATION.md), [hashes](../results/validation/hashes.csv), [pair ledger](../results/validation/pairs.csv) | Four clean validation passes. 15 held-out inputs × 5 policies. All 75 logs reconciled on each compared set. |
| [Supervision](../results/monitor/README.md), [exploratory studies](EXPERIMENTS.md), [review](physics/extension.md) | Corrected reporting, independent guard tests, architecture choices and limitations |
| [Literature](EVIDENCE.md), [physics](PHYSICS.md), [critique](CRITIQUE.md) | Checked claims and dates, material candidates, independent bounds, falsification and energy sensitivities |
| [Offline workflow](../.github/workflows/offline.yml) | CI for Windows and Linux. Read-only repository permission, fixed action revisions, no credentials persisted and no publishing. [View hosted runs](https://github.com/eggsyzac-lab/detech-d15/actions/workflows/offline.yml). |

Original archive SHA-256 was `1decbe1b720421514bc17d85ae91dbc02cb1b08242871cf9f714523f88251ce9`. The [plan manifest](plan.sha256) and [candidate manifest](candidate.sha256) freeze different stages. The thermal-screen CSV retains the supplied CRLF bytes. Keep automatic line-ending conversion off for this file. The optional [file ledger](../SHA256SUMS) covers the full snapshot except the ledger itself.

## Run the checks

Use a fresh extraction. [README commands](../README.md) run on PowerShell or POSIX shells with Python on PATH. These additional commands reproduce the studies and raw evidence. Outputs at the default paths refresh the associated generated files. Run Python without optimization to enable assertions.

```text
python -B verification/mutations.py
python -B reviews/physics/check.py
python -B -m reviews.challenges.replay
python -B -m reviews.challenges.check_pairs
python -B studies/architecture.py
python -B studies/rail_audit.py
python -B studies/headroom.py
python -B reviews/physics/extension.py
python -B studies/supervise.py
python -B studies/heldout.py --raw build/validation-raw/a
python -B rtl/check.py
```

The included [raw archive](../results/validation/D15-raw-logs.zip) holds the first validation pass, 15 inputs and 75 policy logs at the ZIP root. Its SHA-256 is `e4cd71f8af9a720918c991dc7d37a6878ce09fa38c89d19fe79324a97236bdb2`. Pass `results/validation/D15-raw-logs.zip` to `--raw` in the plotting or supervision script. The validation command in the README can also regenerate the JSON in a fresh directory. Log and input hashes verify the contents independently of ZIP packaging.

## Checks actually run

* Windows 11 build 22631, x64. CPython 3.14.6 executed the primary campaign and HDL driver. The lead recounted service, p99, misses and energy from 75 saved logs and checked each digest. [Lead verification code](../studies/heldout.py) does not invoke the simulator.
* A fresh Git index export with prior development outputs removed ran CPython 3.12.16. The [command log](../results/checks/clean.log) covers core and supplemental tests, model commands, adversarial cases, independent studies and reading the raw ZIP. The regenerated 34 files matched byte for byte. The full validation reruns used 3.14.6.
* After publication the [first hosted workflow](https://github.com/eggsyzac-lab/detech-d15/actions/runs/50599918388) passed on Ubuntu and Windows with CPython 3.11 and 3.14. Its scope includes software tests, vectors, trace digests, mutations, physics tables and a mixed replay with job supervision. Full validation and RTL checks ran separately on the research host.
* The [HDL log](../results/hdl/check.log) includes the complete successful invocation and warning review is in the [tool record](../results/hdl/README.md). Optional packages, local caches and binary simulation products are excluded.
* Local delivery checks include relative Markdown destinations, all CSV and JSON files, XML parsing, visual review of the supplied PDF and new plots, staged whitespace checks, packet identities, path and credential pattern scans, archive integrity and clean execution. These are technical checks only. Some external sources could be read only through publisher indexing. No independent rights clearance or exhaustive security audit is claimed.

The [owner checklist](../docs/RELEASE.md) records the original release plan. Binary files comprise the supplied blueprint and a ZIP of synthetic JSON traces and logs. No proprietary models, external media, tools, foundry files, FPGA images or device traces are included.
