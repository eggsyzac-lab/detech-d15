"""Isolated architecture sensitivity. No policy or validation imports."""
from collections import OrderedDict
import csv
from pathlib import Path

OUT = Path(__file__).resolve().parents[1] / "results" / "architecture"


def save(name, rows):
    with (OUT / name).open("w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=rows[0], lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def traffic(size, background, bypass):
    """Three passes, each visiting six MiB of hot data then a repeating AI set."""
    cache = OrderedDict()
    hits = [0, 0]
    misses = [0, 0]
    for _ in range(3):
        for source, mib in enumerate((6, background)):
            for line in range(mib * 16384):
                key = (source, line)
                if key in cache:
                    cache.move_to_end(key)
                    hits[source] += 1
                else:
                    misses[source] += 1
                    if source and bypass:
                        continue
                    cache[key] = None
                    if len(cache) > size * 16384:
                        cache.popitem(last=False)
    fg, ai = [n // 16384 for n in misses]
    assert all(n % 16384 == 0 for n in misses)
    assert [a + b for a, b in zip(hits, misses)] == [18*16384, 3*background*16384]
    # Closed-form LRU cross-check. Each repeating line has reuse distance
    # (combined working set - one line), except when optional fills bypass.
    assert fg == (6 if size >= 6 + (0 if bypass else background) else 18)
    assert ai == (background if not bypass and size >= 6 + background else 3*background)
    return dict(LLC_MiB=size, AI_set_MiB=background, AI_bypass=int(bypass),
                FG_reads_MiB=fg, AI_reads_MiB=ai, total_MiB=fg+ai)


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    save("cache.csv", [traffic(s, a, b) for s in (4, 8, 16)
                       for a in (2, 6, 12) for b in (False, True)])
    rows = []
    for groups in (4, 8, 12):
        peak = groups * 64 * 2  # GFLOP/s at the assumed 1 GHz
        for bandwidth in (40, 80):
            for intensity in (4, 12, 24):
                rows.append(dict(groups=groups, GPU_GB_s=bandwidth, FLOP_byte=intensity,
                                 peak_GFLOP_s=peak, ceiling_GFLOP_s=min(peak, bandwidth*intensity)))
    save("roofline.csv", rows)
    save("tiles.csv", [dict(edge_px=e, samples=n, tiles_per_frame=((1920+e-1)//e)*((1080+e-1)//e),
                            double_buffer_B=2*e*e*8*n, remaining_B=65536-2*e*e*8*n)
                       for e in (16, 32) for n in (1, 4)])
    print("PASS 18 cache simulations checked against reuse distance, 18 ceilings, 4 tile budgets")


if __name__ == "__main__":
    main()
