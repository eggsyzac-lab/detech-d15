"""D15-02 independent energy and thermal sensitivity, development seed 42 only."""
import argparse
import csv
from hashlib import sha256
from io import StringIO
from math import ceil, exp
from pathlib import Path
import sys
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from d15.trace import canonical
from phase2 import engine, workloads

OUT = ROOT / "results" / "phase2" / "physics"
SPEND = engine.spend
TAIL = 3000
MARGIN = 1200
STRESS = (
    # Label, percentage change to both service costs, local temperature offset,
    # leakage at 60 C (uJ/ms), exponential temperature scale (K).
    ("nominal", 0, 0, 500, 40),
    ("cost1", 1, 0, 500, 40),
    ("cost5", 5, 0, 500, 40),
    ("cost10", 10, 0, 500, 40),
    ("hotspot", 0, 2, 500, 40),
    ("combined", 5, 2, 600, 33.105),
)


def guarded(available, room_uJ, fg_request, ai_request, *, cost_uJ=8):
    reserve = min(MARGIN, room_uJ)
    f, a, left = SPEND(available, room_uJ-reserve, fg_request, ai_request,
                       cost_uJ=cost_uJ)
    return f, a, left + reserve


def thermal(events, cap, label, pct, offset, scale, slope):
    """Open-loop repricing of the exact same service, independent heat recurrence."""
    tj, ts = 60.0, 55.0
    excess, peak, over, total = 0, 0, 0, 0
    peak_c, max_gap = tj, 0.0
    for x in events:
        work = 5*x["fg_served"] + 8*x["ai_served"]
        assert x["A"] <= 1354 and work <= cap-3500
        fixed = 3500+x["aux_uJ"]+round(scale*exp((tj+offset-60)/slope))
        # Integer hundredths of a microjoule, including fractional credit costs.
        energy = fixed*100 + work*(100+pct)
        total += energy
        excess += max(0, energy-100*cap)
        peak = max(peak, energy)
        over += energy > 100*cap
        # One watt injected at spreader. Advance both nodes from the old state.
        flow = (tj-ts)/0.45
        ts += (flow + 1 - (ts-35)/2.55)/10500
        tj += (energy/100000 - 1 - flow)/1500
        peak_c = max(tj, peak_c)
        max_gap = max(max_gap, tj-x["Tj_C"])
        if label == "nominal":
            assert energy == x["energy_uJ"]*100
            assert abs(x["Tj_C"]-tj) < 1e-7 and abs(x["Ts_C"]-ts) < 1e-7
        if label == "combined":
            assert 35 <= x["Tj_C"] <= 90 and max_gap < 1
    return dict(stress=label, over_ms=over, excess_uJ=f"{excess/100:.2f}",
                peak_uJ=f"{peak/100:.2f}", energy_3s_uJ=f"{total/100:.2f}",
                peak_node_C=f"{peak_c:.5f}", max_node_rise_vs_nominal_K=f"{max_gap:.5f}")


def replay(scenario, watts, policy, margin):
    tr = workloads.generate(scenario, 42)
    tr["config"]["cap_W"] = watts
    with patch.object(engine, "spend", guarded if margin else SPEND):
        data = engine.run(tr, policy, horizon_ms=TAIL)
    events, jobs = data["events"], data["jobs"]
    assert len(events) == TAIL and engine.spend is SPEND
    assert tr["config"]["initial_j_C"] == 60 and tr["config"]["initial_s_C"] == 55
    assert tr["config"]["inlet_C"] == 35 and tr["config"]["R_mK_W"] == 3000
    assert tr["config"]["cost_uJ"] == 8
    unfinished = sum(j["left"] for j in jobs)
    stop = TAIL if unfinished else max(1000, (max(j["done3"] for j in jobs)+2)//3)
    own = sum(x["energy_uJ"] for x in events[:stop])
    assert (stop, own) == (data["metrics"]["work_ms"], data["metrics"]["work_uJ"])
    assert all(not x["ai_served"] and not x["fg_served"] for x in events[stop:])
    assert all(x["A"] >= x["ai_served"]+x["fg_served"] for x in events)
    frames = {}
    for j in jobs:
        if j["kind"] == "fg":
            frames.setdefault(j["deadline3"], []).append(j)
    delays, misses = [], 0
    for deadline, parts in frames.items():
        if any(j["left"] for j in parts):
            misses += 1
        else:
            finish = max(j["done3"] for j in parts)
            misses += finish > deadline
            delays.append(finish-min(j["release3"] for j in parts))
    common = sum(x["energy_uJ"] for x in events)
    fixed = own + (TAIL-stop)*5500
    service = sum(5*x["fg_served"]+8*x["ai_served"] for x in events)
    aux = sum(x["aux_uJ"] for x in events)
    leakage = sum(x["leak_uJ"] for x in events)
    assert common == TAIL*3500 + aux + leakage + service
    key = dict(scenario=scenario, seed=42, cap_W=watts, policy=policy, reserve_uJ=margin)
    stress = [dict(**key, **thermal(events, watts*1000, *s)) for s in STRESS]
    # A separate bounded-average thought experiment. Spread non-service energy
    # equally among thirds, charge actual dispatches to the third where issued.
    peaks = []
    for s in data["slices"]:
        e = events[s["ms"]]
        bg = 3500 + e["aux_uJ"] + e["leak_uJ"]
        peaks.append(bg + 3*(5*s["fg_served"] + 8*s["ai_served"]))
    assert sum(peaks) == common*3
    return dict(**key, ai_1s=sum(x["ai_served"] for x in events[:1000]),
                completed_ai_1s=sum(j["kind"]=="ai" and j["done3"] is not None
                                    and j["done3"] <= 3000 for j in jobs),
                misses=misses, frames=len(frames),
                p99_thirds=sorted(delays)[ceil(.99*len(delays))-1] if delays else "",
                leftover=unfinished, own_ms=stop, own_uJ=own, flat_3s_uJ=fixed,
                thermal_3s_uJ=common, service_uJ=service, aux_uJ=aux, leak_uJ=leakage,
                peak_third_avg_mW=max(peaks), thirds_above_limit=sum(p > watts*1000 for p in peaks),
                trace_sha256=sha256(canonical(tr)).hexdigest()), stress


def save(name, rows, write):
    f = StringIO()
    table = csv.DictWriter(f, fieldnames=rows[0], lineterminator="\n")
    table.writeheader()
    table.writerows(rows)
    p = OUT / name
    if write:
        OUT.mkdir(parents=True, exist_ok=True)
        p.write_bytes(f.getvalue().encode())
    else:
        assert p.read_text(encoding="utf-8") == f.getvalue(), name
    print(name, len(rows), "rows")


def main(write):
    summary, stress = [], []
    for case in ("mixed", "render", "noisy", "staged"):
        for watts in (15, 12):
            for policy in engine.POLICIES:
                if policy == "fg":
                    continue
                for reserve in (0, MARGIN):
                    row, variants = replay(case, watts, policy, reserve)
                    summary.append(row)
                    stress.extend(variants)
    assert len(summary) == 112 and len(stress) == 672
    save("time.csv", summary, write)
    save("uncertainty.csv", stress, write)


if __name__ == "__main__":
    if not __debug__:
        raise SystemExit("Enable assertions")
    p = argparse.ArgumentParser()
    p.add_argument("--write", action="store_true")
    main(p.parse_args().write)
