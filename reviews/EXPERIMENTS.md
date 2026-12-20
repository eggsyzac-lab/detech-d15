# Architecture alternatives and power experiments

These supplementary experiments use the development set or explicitly invented traffic, separate from the primary comparison. The [independent checker](physics/extension.md) reproduced all 48 grant experiments, 18 cache cases, 18 analytical roofs and four tile budgets.

## Why the forecast passed when energy failed

Run `python -B studies/rail_audit.py`. The [five component sums](../results/checks/rail_components.csv) reconcile all 5,772 epochs of the seed-42 mixed replay. In µJ per ms, the predicted error is

```text
actual − forecast = 5 × (served foreground − min(S,D))
                  + 8 × (served AI − grant)
                  + current leakage − delayed leakage
```

Of the 24 [D15 overshoots](../results/checks/overruns.csv), 23 follow a fractional foreground arrival into an initially empty queue. A 1 µJ leakage error accounts for the other. At ms 433, 14,998 µJ predicted plus 167 new foreground credits × 5 µJ gives 15,833 µJ. The total excess is 11,689 µJ. D15 and fixed paid identical foreground and AI variable costs of 3.448945 and 3.763664 J. The energy difference is in the duration of the fixed load, discretionary activity and leakage.

### An explicit service ceiling

Run `python -B studies/headroom.py`. This separate experiment intercepts the software grant in memory and restores the original function after each run. It leaves RTL and the frozen candidate unchanged. Use a 15,000 µJ budget, a known **generator** maximum usable supply of floor(1,290 × 1.05) = 1,354, and an assumed 10 µJ leakage error margin. Let U be base minus predicted foreground cost. For f foreground and a AI credits served under grant g,

```text
E ≤ U + 10 + 5(f+a) + 3a ≤ U + 10 + 5 × 1,354 + 3g
g_new = min(g, max(0, floor((15,000 − U − 10 − 6,770) / 3)))
```

This bound requires U ≤ 8,220 µJ. Above that, even zero AI cannot guarantee compliance. It also requires the supply, sensor error and service costs to be bounded in the stated units. No future event informs the grant. A faster memory path can actually violate this bound by serving more work. Recompute it for each cost or bus. It is a software experiment only.

| D15 development scenario | Window AI credits before → after | High epochs before → after | Drain ms before → after |
|---|---:|---:|---:|
| Mixed | 470,458 → 423,423 | 24 → 0 | 0 → 52 |
| Render | 380,482 → 324,086 | 8 → 0 | 75 → 161 |
| Pressure | 78,000 → 78,000 | 41 → 0 | 323 → 423 |
| Hot | 0 → 0 | 0 → 0 | 2,000 → 2,000, both incomplete |

The [48 rows](../results/checks/headroom.csv) cross eight cases with three policies and two treatments. Across guarded runs, zero of 37,985 epochs exceeded target, including drain. The original arms had 368 of 37,166. The mixed D15 run spent an extra 0.285241 J. Hot restart still left 460,000 credits. This is a candidate for fresh testing under bounded service and a separate response to excessive base power. No tuning or retrospective scoring against held-out seeds was performed.

## Change data movement before adding compute

Run `python -B studies/architecture.py`. The tests isolate trade-offs, without equating nominal arithmetic to game performance.

* **Cache simulation.** Repeat a read-only scan of a 6 MiB foreground set followed by a disjoint 2, 6 or 12 MiB AI set three times. Model 64-byte lines, cold fully associative LRU, 4/8/16 MiB and either ordinary fills or bypass for all AI misses. The [cache table](../results/architecture/cache.csv) checks each result by reuse distance. With 8 MiB and a 6 MiB AI set, bypass cuts total reads from 36 to 24 MiB. With a 2 MiB AI set, bypass raises them from 8 to 12 MiB. Test a software hint for streaming weights while retaining reused blocks. Measure conflicts, leakage, coherence and useful bytes before choosing capacity.
* **Graphics ceilings.** At one FMA per 64 lanes per group per cycle at 1 GHz, four, eight and twelve groups give peak rates of 512, 1,024 and 1,536 GFLOP/s. Take the smaller of peak and sustained GPU GB/s × arithmetic intensity. At 80 GB/s and 12 FLOP/byte, both eight and twelve groups hit the same 960 GFLOP/s [roof](../results/architecture/roofline.csv). At 24 FLOP/byte the extra groups could raise the bound. The assumed 80 GB/s already consumes most nominal shared bandwidth. Separate memory-stall time from useful lane utilization before adding groups.
* **Tile storage.** At 1,920 × 1,080 with 8 bytes per sample for color plus depth, two four-sample 32² tiles consume a whole 64 KiB store before metadata. Two 16² tiles leave 48 KiB, at [four times the tile count](../results/architecture/tiles.csv). Profile bin-list traffic and spills at matched output quality.
* **CPU and AI alternatives.** Keep the proposed 2+4 CPU as a workload hypothesis. Compare 4+4 only after separating submission-fence stalls from worker saturation. Additional cores cannot eliminate an empty producer queue by themselves. A naïve single-column mapping uses 16/256 = 6.25% of the 16×16 MAC slots. Benchmark a vector reduction path, a tiled prefill path and GPU-only inference with equal precision and quality, including copies and fallback. [FlashAttention, Dao et al., 2022](https://arxiv.org/abs/2205.14135) motivates reducing attention traffic by tiling. [MELT, Laskaridis et al., 2024](https://arxiv.org/abs/2403.12844) motivates separating device, runtime and accuracy effects. Neither study measures D15. No extra compute tile was implemented.

See [device physics, contacts, interconnect and cooling](PHYSICS.md) for the corresponding physical constraints.
