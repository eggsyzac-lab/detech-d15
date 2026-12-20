# AI job supervision

**Correction after candidate freeze.** The original simulator records queue-wide gaps. This [separate supervisor](../../studies/supervise.py) consumes newly arrived AI jobs and actual service in chronological order. It keeps the counter for each pending job, including any waiting behind an earlier request. It never changes a grant. Reporting and service guarantees are separate.

The 100th full millisecond without a single served credit raises one alert. Further denial keeps the counter running until service resets it. `start_ms` is inclusive, `alert_at_ms` is the end boundary of the 100th epoch and `remaining` is unserved credit count at that boundary. E.g. a request denied from 150 through 249 alerts at 250 ms. All generated AI jobs arrive on integer boundaries. The supervisor rejects fractional AI releases. The original event columns `stall` and `denied` retain their aggregate meaning.

| Set | Per-run totals | Per-job threshold crossings |
|---|---|---|
| 75 held-out logs | [Summary](heldout/summary.csv) | [777 alerts](heldout/alerts.csv) |
| 85 development runs | [Summary](dev/summary.csv) | [1,294 alerts](dev/alerts.csv) |
| 145 sensitivity runs | [Summary](sweep/summary.csv) | [993 alerts](sweep/alerts.csv) |

These sets include repeated baselines, distinct workload durations and the foreground-only control. Never sum them as independent samples. See [the second reconstruction](../../reviews/JOB-TEST.md) for the scenario counts. All 75 held-out replay logs were verified against the original hashes before analysis. Development and sensitivity runs check all recorded summary fields before reporting.

```text
python -B -m unittest studies.test_monitor -v
python -B studies/supervise.py --bundle results/mixed --out build/monitor
python -B studies/supervise.py
python -B studies/supervise.py --raw ../validation-raw/a
python -B verification/job_check.py ../validation-raw/a
```

Use [validation replay](../../reviews/VALIDATION.md) with `--keep ../validation-raw` first or pass the companion ZIP directly to `--raw`. For a new simulation use `--bundle` on its output directory. The monitor is streaming-capable, exercised here by replay. Automatic dispatch to firmware was outside scope.
