"""Check raw logs without importing any production code, including metric functions."""
import csv
from fractions import Fraction
from itertools import groupby
import json
from math import ceil
from pathlib import Path
from statistics import median

from freeze import ROOT, digest, encode


def require(flag, *msg):
    if not flag:
        raise ValueError(msg)


def inspect(trace, policy, raw):
    """Rebuild remaining work, subslot completions and energy from input + events."""
    cfg = trace["config"]
    window = cfg["window_ms"]
    arrivals = [j for j in trace["jobs"] if policy != "fg" or j["kind"] == "fg"]
    balance = {j["id"]: j["credits"] for j in arrivals}
    complete_at = {}
    released = {"fg": [], "ai": []}
    seen = 0
    ledger = []
    denied = 0
    events = raw["events"]
    require(window <= len(events) <= len(trace["supply"]), "duration")
    for t, e in enumerate(events):
        require(e["ms"] == t and e["window"] == (t < window), "clock", t)
        A = trace["supply"][t]["A"]
        require(A == e["A"] and e["S"] == e["B"] - e["H"], "service", t)
        grant = e["grant"]
        blocked = any(e[x] for x in ("hold", "infeasible", "over", "fault"))
        require(e["reduce"] == blocked and 0 <= grant <= min(e["S"], e["Q"])
                and (not blocked or grant == 0), "protection", t)
        require(e["cap_uJ"] == cfg["cap_W"] * 1000
                and grant * cfg["cost_uJ"] <= max(0, e["cap_uJ"] - e["base_uJ"]),
                "predicted cap", t)
        requested = dict(fg=0, ai=0)
        served = dict(fg=0, ai=0)
        fg_budget = A - (grant if e["S"] <= A else 0)
        # Divide the epoch into three parts, putting remainders at the end.
        n, r = divmod(A, 3)
        for k, slots in enumerate([n] * (3-r) + [n+1] * r):
            now = t*3+k
            while seen < len(arrivals) and arrivals[seen]["release3"] == now:
                job = arrivals[seen]
                seen += 1
                requested[job["kind"]] += job["credits"]
                released[job["kind"]].append(job)
            if k == 0:
                fg, ai = (sum(balance[j["id"]] for j in released[q]) for q in ("fg", "ai"))
                require((e["F"], e["ready_ai"], e["Q"]) == (fg, ai, min(65535, ai)), "ready", t)
            for kind, max_total in (("fg", fg_budget), ("ai", grant)):
                queue = released[kind]
                while slots and queue and served[kind] < max_total:
                    head = min(queue, key=lambda j: (j["deadline3"] or 0, j["release3"], j["id"]))
                    idx = head["id"]
                    amount = min(balance[idx], slots, max_total - served[kind])
                    balance[idx] -= amount
                    slots -= amount
                    served[kind] += amount
                    if not balance[idx]:
                        queue.remove(head)
                        complete_at[idx] = now + 1
        for kind in served:
            require(requested[kind] == e[kind + "_requested"]
                    and served[kind] == e[kind + "_served"], kind, "traffic", t)
        require(A == sum(served.values()) + e["wasted"] and e["wasted"] >= 0, "waste", t)
        denied = denied + 1 if ai and not served["ai"] else 0
        require(e["denied"] == denied and e["stall"] == (denied == 100), "stall", t)
        energy = (3500 + e["leak_uJ"] + e["aux_uJ"]
                  + served["fg"] * 5 + served["ai"] * cfg["cost_uJ"])
        require(energy == e["energy_uJ"] and e["over_actual"] == (energy > e["cap_uJ"]), "energy", t)
        ledger.append(energy)
    require(seen == len(arrivals) == len(raw["jobs"]), "jobs missing")
    for end, orig in zip(raw["jobs"], arrivals):
        idx = orig["id"]
        require(end == dict(orig, done3=complete_at.get(idx), left=balance[idx]), "completion", idx)
    require(len(events) == (len(trace["supply"]) if any(balance.values()) else
                            max(window, ceil(max(complete_at.values(), default=0)/3))), "drain cutoff")
    foreground = [j for j in arrivals if j["kind"] == "fg"]
    latency = sorted(complete_at[j["id"]] - j["release3"] for j in foreground if j["id"] in complete_at)
    p99 = latency[ceil(Fraction(99 * len(latency), 100))-1] if latency else None
    late = sum(j["id"] not in complete_at or complete_at[j["id"]] > j["deadline3"] for j in foreground)
    total = lambda k: sum(e[k] for e in events)
    stats = dict(fg_misses=late, miss_fraction=late/len(foreground),
                 p99_ms=None if p99 is None else p99 / 3, ai_granted=total("grant"),
                 ai_window=sum(e["ai_served"] for e in events[:window]),
                 complete=not any(balance.values()), window_ms=window, drain_ms=len(events)-window,
                 energy_uJ=sum(ledger), window_uJ=sum(ledger[:window]),
                 stalls=total("stall"), max_denied=max(e["denied"] for e in events),
                 over_epochs=total("over_actual"), forecast_over_epochs=total("over"),
                 shutdown_epochs=total("shutdown"), hold_epochs=total("hold"),
                 fault_epochs=total("fault"), infeasible_epochs=total("infeasible"),
                 wasted=total("wasted"), peak_C=max([cfg["initial_j_C"]] + [e["Tj_C"] for e in events]))
    for q in ("fg", "ai"):
        jobs = [j for j in arrivals if j["kind"] == q]
        stats[q + "_jobs"] = len(jobs)
        stats[q + "_done"] = sum(j["id"] in complete_at for j in jobs)
        stats[q + "_left"] = sum(balance[j["id"]] for j in jobs)
        stats[q + "_requested"] = sum(j["credits"] for j in jobs)
        stats[q + "_served"] = stats[q + "_requested"] - stats[q + "_left"]
        require(total(q + "_served") == stats[q + "_served"], "work balance", q)
    require(stats == raw["metrics"], trace["seed"], policy, "summary", stats, raw["metrics"])
    return dict(scenario=cfg["scenario"], seed=trace["seed"], policy=policy, p99_thirds=p99,
                **stats, window_over_epochs=sum(e["over_actual"] for e in events[:window]),
                peak_uJ=max(ledger), excess_uJ=sum(max(0, v-1000*cfg["cap_W"]) for v in ledger))


def compare(b, d):
    keys = ("fg_requested", "ai_requested", "fg_jobs", "ai_jobs")
    require(all(b[k] == d[k] for k in keys), "different work")
    eligible = bool(b["complete"] and d["complete"] and b["ai_window"] and b["fg_jobs"])
    row = dict(scenario=b["scenario"], seed=b["seed"], baseline=b["policy"], eligible=int(eligible))
    for k in ("ai_window", "p99_thirds", "fg_misses", "fg_jobs", "energy_uJ", "drain_ms", "over_epochs"):
        row["base_" + k] = b[k]
        row["d15_" + k] = d[k]
    if eligible:
        gain = Fraction(d["ai_window"], b["ai_window"]) - 1
        ratio = Fraction(d["p99_thirds"], b["p99_thirds"])
        diff = Fraction(d["fg_misses"] - b["fg_misses"], b["fg_jobs"])
        energy = d["energy_uJ"] - b["energy_uJ"]
        gates = dict(ai=gain >= Fraction(1, 10), tail=ratio <= Fraction(21, 20),
                     miss=diff <= Fraction(1, 200), energy=energy <= 0)
        row.update(ai_gain_pct=float(gain*100), tail_ratio=float(ratio),
                   miss_delta_pp=float(100*diff), energy_delta_uJ=energy,
                   **{k+"_pass": int(v) for k, v in gates.items()}, four_pass=int(all(gates.values())))
    else:
        row.update(ai_gain_pct=None, tail_ratio=None, miss_delta_pp=None, energy_delta_uJ=None,
                   ai_pass=None, tail_pass=None, miss_pass=None, energy_pass=None, four_pass=0)
    return row


def save(path, items):
    with path.open("w", encoding="utf-8", newline="") as f:
        out = csv.DictWriter(f, fieldnames=list(items[0]), lineterminator="\n")
        out.writeheader()
        out.writerows(items)


def audit(folder, dest):
    manifest = json.loads((ROOT / "validation/traces.json").read_bytes())
    records, comparisons, hashes = [], [], []
    for key, locked in manifest.items():
        data = (folder / "a" / f"{key}.json").read_bytes()
        require(digest(data) == locked and data == (folder / "b" / f"{key}.json").read_bytes(), key)
        trace = json.loads(data)
        stats = {}
        for policy in ("fg", "fixed", "greedy", "floor", "d15"):
            name = f"{key}-{policy}.json"
            a, b = [(folder / i / name).read_bytes() for i in "ab"]
            require(a == b, name, "clean reruns differ")
            raw = json.loads(a)
            require(raw["prefix_hash"] == digest(encode(raw["events"][:491])), "prefix")
            stats[policy] = inspect(trace, policy, raw)
            records.append(stats[policy])
            hashes.append(dict(log=name, input_sha256=locked, clean_a=digest(a), clean_b=digest(b),
                               prefix491=raw["prefix_hash"], changed_suffix=raw["changed_suffix_hash"]))
        comparisons.extend(compare(stats[x], stats["d15"]) for x in ("fixed", "floor"))
    ranges = []
    for scenario, group in groupby(comparisons, key=lambda r: r["scenario"]):
        pairs = [r for r in group if r["baseline"] == "fixed"]
        for measure in ("ai_gain_pct", "tail_ratio", "miss_delta_pp", "energy_delta_uJ"):
            vals = [r[measure] for r in pairs if r["eligible"]]
            ranges.append(dict(scenario=scenario, metric=measure, eligible=len(vals),
                               low=min(vals, default=None), median=median(vals) if vals else None,
                               high=max(vals, default=None)))
    dest.mkdir(parents=True, exist_ok=True)
    for name, data in (("runs", records), ("pairs", comparisons), ("hashes", hashes), ("ranges", ranges)):
        save(dest / (name+".csv"), data)
    print(len(records), "identical run logs and independently reconciled summaries")
    print(sum(r["window_ms"]+r["drain_ms"] for r in records), "epochs checked per pass")
