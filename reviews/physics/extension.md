# Independent review of the exploratory studies

Run `python -B reviews/physics/extension.py` from the repository root. The [checker](extension.py) shares the simulator and traces, but independently enumerates the admissible grant and reconstructs all reported numerical outcomes from events and jobs. This is a development check on seed 42 only.

## Energy headroom

All 48 [replay rows](../../results/checks/headroom.csv) agreed. The 24 original runs had 368 epochs over target out of 37,166, peaking at 15,833 µJ. The 24 guarded runs had zero over 37,985 epochs, peaking at 14,990 µJ. Counts include drain and multiple policies.

Let B₀ denote predicted overhead, auxiliary work and leakage. With actual foreground f, AI a ≤ grant g and f+a ≤ 1,354, actual energy is at most B₀ + 10 + 5 × 1,354 + 3g µJ if the leakage underestimate stays ≤10 µJ. Observed maxima were 1,354 credits, 1 µJ underestimate and B₀ = 5,867 µJ. The bound requires B₀ ≤ 8,220 µJ even at g = 0. For example, B₀ = 8,221, a 10 µJ underestimate and 1,354 foreground credits would consume 15,001 µJ despite denying AI. That example is outside the measured model range. Recheck the service ceiling, cost coefficients, unsaturated base arithmetic and sensor uncertainty before transfer to other conditions.

**Regression.** In mixed D15 the cap reduced AI service from 470,458 to 423,423 credits and added 52 ms of drain and 285,241 µJ. Hot restart still leaves 460,000 credits outstanding. Guarding cannot establish a hardware power limit or resolve thermal lockout.

## Architecture arithmetic

* All 18 [cache rows](../../results/architecture/cache.csv) matched a separate recency list of aligned 1 MiB groups. In an 8 MiB cache, bypass cuts reads from 36 to 24 MiB with a 6 MiB AI set, but raises reads from 8 to 12 MiB with a 2 MiB AI set. Reuse reverses the choice. These cyclic, read-only traces omit associativity conflicts, coherence and leakage.
* All 18 [roofline bounds](../../results/architecture/roofline.csv) matched the reciprocal of the larger ideal compute or memory time per operation. At 80 GB/s and 12 FLOP/byte, 8 and 12 groups both top out at 960 GFLOP/s. Sustaining 80 GB/s on the nominal 88.7432 GB/s shared path leaves under 9 GB/s for all other clients before extra reservations.
* All four [tile rows](../../results/architecture/tiles.csv) match edge-inclusive counts and full tile storage. Two 32 × 32 four-sample buffers exhaust 64 KiB before metadata. Reducing the edge to 16 frees 48 KiB but quadruples tile count. Neither outcome determines frame rate.
