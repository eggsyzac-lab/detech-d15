# Single trace · synthetic replay

D15-01/replay-1 · simulation · seed 42 · 1 input × five policies

AI counts actual credits in the fixed window. Total rail energy includes drain. Compare joules only between complete active policies on the same input. FG-only excludes AI. An incomplete tail covers completed jobs only.

Each credit is 65,536 bytes. An overrun is a modeled epoch above its target. Stalls count distinct denial streaks reaching 100 ms.

See [full metrics](metrics.csv) and [inputs and hashes](summary.json).

[Events](events.csv) · [Jobs](jobs.csv) · [Exact input](trace.json) · [Misses](misses.svg) · [Junction temperature](temperature.svg) · [Energy](energy.svg)

| Input | Policy | AI credits | FG misses / jobs | p99 ms | J | Drain ms | Left FG / AI | Stalls | Overruns |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|
| mixed | fg | 0 | 0 / 60 | 13.667 | 8.941195 | 0 | 0 / 0 | 0 | 0 |
| mixed | fixed | 222,173 | 0 / 60 | 15.667 | 16.948096 | 772 | 0 / 0 | 0 | 0 |
| mixed | greedy | 470,458 | 3 / 60 | 17.333 | 12.714907 | 0 | 0 / 0 | 0 | 22 |
| mixed | floor | 470,458 | 0 / 60 | 16.333 | 12.714911 | 0 | 0 / 0 | 0 | 24 |
| mixed | d15 | 470,458 | 0 / 60 | 16.333 | 12.714912 | 0 | 0 / 0 | 0 | 24 |
