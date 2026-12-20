"""Development witnesses and common-horizon tests. No holdout execution."""
import csv
from copy import deepcopy
from pathlib import Path

from d15 import sim, trace
from phase2 import engine, workloads
from phase2.analysis import score

OUT = Path(__file__).resolve().parents[2] / "results/phase2/critique"


def table(name, rows):
    with (OUT / name).open("w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=rows[0].keys(), lineterminator="\n")
        w.writeheader()
        w.writerows(rows)


def fresh(ms, **kw):
    t = trace.generate(dict(scenario="constant", window_ms=ms, drain_ms=0, **kw), 42)
    t["jobs"] = []
    return t


def job(name, release, n, deadline=None):
    return dict(id=name, release3=release, credits=n, deadline3=deadline,
                kind="ai" if deadline is None else "fg")


def challenges():
    for width in (1, 64, 128):
        t = fresh(1000)
        t["jobs"] = [job("a", 0, 20000)]
        for ms, s in enumerate(t["supply"]):
            s["A"] = width if (ms+1) % 99 == 0 else 0
        if width == 128:
            t["jobs"].append(job("b", 0, 64))
        yield "pulse"+str(width), t
    for gap in (99, 100, 101):
        t = fresh(110)
        t["jobs"] = [job("a", 21, 64)]
        for s in t["supply"][7:7+gap]:
            s["A"] = 0
        yield "gap"+str(gap), t
    t = fresh(25)
    t["jobs"] = [job("a", 21, 1200), job("f", 21, 1290, 51)]
    for s in t["supply"][8:17]:
        s["A"] = 0
    yield "reserveThenOutage", t
    t = fresh(10, cap_W=12)
    t["jobs"] = [job("a", 21, 1200), job("f", 23, 430, 24)]
    yield "unknown12W", t
    t = fresh(10, cap_W=3)
    t["jobs"] = [job("a", 21, 1), job("f", 21, 1, 24)]
    yield "impossible", t


def moving(raw):
    # Spread the non-traffic component uniformly across each ms. Represent
    # all slice energy in thirds of a microjoule, retaining exact sums.
    entries = []
    for r in raw["slices"]:
        e = raw["events"][r["ms"]]
        fixed = 3500 + e["leak_uJ"] + e["aux_uJ"]
        debit = 5*r["fg_served"] + 8*r["ai_served"]
        assert r["energy_after_uJ"] - r["energy_before_uJ"] == debit
        assert not (r["blocked"] and r["ai_served"])
        entries.append(fixed + 3*debit)
    sums = [sum(entries[i:i+3]) for i in range(len(entries)-2)]
    assert sums[::3] == [3*e["energy_uJ"] for e in raw["events"]]
    return max(sums), sums.index(max(sums))


def observe(case, tr, policy):
    raw = sim.run(tr, "d15") if policy == "legacy" else engine.run(tr, policy)
    m = score(tr, raw)
    horizon = len(tr["supply"])
    if policy == "legacy":
        extended = deepcopy(tr)
        extended["config"].update(window_ms=horizon, drain_ms=0)
        full = sim.run(extended, "d15")
        peak3 = start3 = None
    else:
        full = engine.run(tr, policy, horizon_ms=horizon)
        peak3, start3 = moving(raw)
    assert len(full["events"]) == horizon
    for a, b in zip(raw["events"], full["events"]):
        assert all(a[k] == b[k] for k in a if k != "window")
    for kind in ("fg", "ai"):
        records = [j for j in raw["jobs"] if j["kind"] == kind]
        total = sum(r[kind+"_served"] for r in raw["events"])
        assert sum(j["credits"]-j["left"] for j in records) == total
    return dict(case=case, policy=policy, **{k:m[k] for k in (
        "fg_misses", "p99_3", "ai_window", "ai_done_window", "ai_p99_3", "ai_max_first3",
        "max_gap3", "job_stalls", "weak_stalls", "underserved_windows", "min_ai_fraction",
        "fg_left", "ai_left", "complete", "over_epochs", "peak_uJ", "excess_uJ",
        "base_excess", "drain_ms", "energy_uJ", "common_uJ")},
        horizon_ms=horizon, thermal_horizon_uJ=sum(e["energy_uJ"] for e in full["events"]),
        moving_peak_thirds_uJ=peak3, moving_start3=start3), raw


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    tests, slices, jobs = [], [], []
    for case, t in challenges():
        for p in ("fg", "priority", "reclaim", "fifo", "d15_02"):
            row, result = observe(case, t, p)
            tests.append(row)
            for j in result["jobs"]:
                jobs.append(dict(case=case, policy=p, **j))
            if case in ("reserveThenOutage", "unknown12W"):
                for item in result["slices"][21:24]:
                    slices.append(dict(case=case, policy=p, **{k:v for k,v in item.items()
                                                            if isinstance(v,int)}))
            if case == "unknown12W":
                alternate = deepcopy(t)
                alternate["jobs"].pop()
                assert result["slices"][:23] == engine.run(alternate, p)["slices"][:23]
    table("witnesses.csv", tests)
    table("jobs.csv", jobs)
    table("slices.csv", slices)
    dev = []
    for case in ("mixed", "render", "noisy", "staged", "hot", "recovery", "blocked"):
        t = workloads.generate(case, 42)
        for p in ("legacy", *engine.POLICIES):
            dev.append(observe(case, t, p)[0])
    table("horizons.csv", dev)
    print(f"{len(tests)} witness runs and {len(dev)} development runs, each with an extended replay")


if __name__ == "__main__":
    main()
