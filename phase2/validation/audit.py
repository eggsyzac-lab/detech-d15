"""Read raw D15-02 logs without importing simulation or production metric code."""
from collections import Counter, defaultdict
from concurrent.futures import ProcessPoolExecutor
import csv
from fractions import Fraction
from itertools import accumulate
import json
from statistics import median

from freeze import HERE, encode, digest
from replay import CUT, POLICIES, require


def p99(values):
    return sorted(values)[(99 * len(values) - 1) // 100] if values else None


def diagnostics(j, acts, end, expected, rows):
    """Compute droughts by differencing absolute progress timestamps."""
    key, start, demand = j["id"], j["release3"], j["credits"]
    finish = j["done3"]
    stop = finish or end
    totals = list(accumulate((acts.get(t, 0) for t in range(start, stop)), initial=0))
    require(totals[-1] == demand - j["left"], key, "lost work")
    stale = []
    for tag, threshold in (("job", 1), ("weak", 64)):
        instants = [start]
        for t, (a, b) in enumerate(zip(totals, totals[1:]), start+1):
            if b == demand or a // threshold < b // threshold:
                instants.append(t)
        instants.append(stop + 1)
        gaps = [(a, b-a-1) for a, b in zip(instants, instants[1:])]
        alarms = [a+300 for a, gap in gaps if gap >= 300]
        for t in alarms:
            expected[tag][t].append(key)
        stale.extend([max(b for _, b in gaps), len(alarms)])
    rolling = [totals[i] - totals[i-300]
               for i in range(300, len(totals)) if totals[i] < demand]
    row = dict(max_gap3=stale[0], job_stalls=stale[1], max_weak3=stale[2],
               weak_stalls=stale[3], min_100ms=min(rolling, default=None),
               underserved_windows=sum(n < 64 for n in rolling))
    rows.append(dict(id=key, release3=start, first3=j["first3"], done3=finish, credits=demand,
                     window_served=j["window_served"], left=j["left"], **row))
    return row


def inspect(key, p, trace, raw):
    cfg = trace["config"]
    legacy = p == "legacy"
    events = raw["events"]
    deadline = cfg["window_ms"]
    since = {"fg": [], "ai": []}
    jobs, by_time = {}, defaultdict(list)
    service = defaultdict(Counter)
    reported = {"job": defaultdict(list), "weak": defaultdict(list)}
    expected = {"job": defaultdict(list), "weak": defaultdict(list)}
    cap = cfg["cap_W"] * 1000
    costs = dict(fg=5, ai=cfg["cost_uJ"])
    for item in trace["jobs"]:
        if p == "fg" and item["kind"] == "ai":
            continue
        name = item["id"]
        require(name not in jobs, key, name)
        by_time[item["release3"]].append(name)
        jobs[name] = dict(item, left=item["credits"], first3=None, done3=None, window_served=0)
    require(deadline <= len(events) <= len(trace["supply"]), "elapsed", key, p)
    if not legacy:
        require(len(raw["slices"]) == 3 * len(events), "subslot count", key, p)
    energy, impossible, denied = [], 0, 0

    for ms, e in enumerate(events):
        supply = trace["supply"][ms]
        require(e["ms"] == ms and e["window"] == (ms < deadline)
                and e["cap_uJ"] == cap and all(e[k] == v for k, v in supply.items()), "clock/supply", ms)
        actual = supply["A"]
        grant = e["grant"]
        spend = 3500 + e["leak_uJ"] + e["aux_uJ"]
        impossible += int(spend > cap)
        block = any(e[x] for x in ("fault", "infeasible", "over", "hold"))
        require(e["reduce"] == block and not (block and grant), "guard", ms)
        if not legacy:
            require(e["impossible_base"] == (spend > cap), "impossible", ms)
        served, requested, alarms = Counter(), Counter(), Counter()
        q, r = divmod(actual, 3)
        for k, available in enumerate([q] * (3-r) + [q+1] * r):
            t = ms*3+k
            for name in by_time[t]:
                j = jobs[name]
                since[j["kind"]].append(name)
                requested[j["kind"]] += j["credits"]
            since["fg"].sort(key=lambda i: (jobs[i]["deadline3"], jobs[i]["release3"], i))
            since["ai"].sort(key=lambda i: (jobs[i]["release3"], i))
            ready = {kind: sum(jobs[i]["left"] for i in names) for kind, names in since.items()}
            if not k:
                require(e["F"] == ready["fg"] and e["ready_ai"] == ready["ai"]
                        and e["Q"] == min(65535, ready["ai"]), "backlog", t)
            if legacy:
                # Legacy only records epochs. Recover subslot transfers by EDF
                # and FIFO and test against epoch service and job finish times.
                fmax = actual if actual < e["S"] else actual - grant
                f = min(available, ready["fg"], fmax - served["fg"])
                a = min(available-f, ready["ai"], grant - served["ai"])
            else:
                s = raw["slices"][t]
                room = max(0, cap-spend)
                require((s["ms"], s["k"], s["t3"], s["available"]) == (ms, k, t, available)
                        and (s["ready_fg"], s["ready_ai"]) == (ready["fg"], ready["ai"])
                        and (s["energy_before_uJ"], s["room_uJ"]) == (spend, room), "slice", t)
                require(s["blocked"] == bool(block or e["impossible_base"] or p == "fg")
                        and not (s["blocked"] and s["ai_served"]), "guard", t)
                f, a = s["fg_served"], s["ai_served"]
                require(f == min(available, room//5, s["fg_request"])
                        and a == min(available-f, (room-5*f)//costs["ai"], s["ai_request"])
                        and s["grant"] == a, "dispatch", t)
                for label in reported:
                    ids = s[label + "_alerts"]
                    if ids:
                        reported[label][t+1].extend(sorted(ids))
                    alarms[label] += len(ids)

            require(0 <= f <= ready["fg"] and 0 <= a <= ready["ai"] and f+a <= available,
                    "capacity", t)
            for kind, count in (("fg", f), ("ai", a)):
                if legacy:
                    alloc = []
                    pending = count
                    for i in since[kind]:
                        if not pending:
                            break
                        n = min(jobs[i]["left"], pending)
                        alloc.append((i, n))
                        pending -= n
                else:
                    alloc = s[kind+"_alloc"]
                require(sum(n for _, n in alloc) == count, "allocation sum", t)
                for name, n in alloc:
                    j = jobs[name]
                    require(name in since[kind] and 0 < n <= j["left"], "release or balance", t, name)
                    if kind == "fg" or p in ("fifo", "legacy"):
                        require(name == since[kind][0], "priority", t, name)
                    service[name][t] += n
                    j["first3"] = j["first3"] or t+1
                    j["left"] -= n
                    if ms < deadline:
                        j["window_served"] += n
                    if not j["left"]:
                        j["done3"] = t+1
                        since[kind].remove(name)
                served[kind] += count
                spend += count * costs[kind]
            if not legacy:
                require(spend == s["energy_after_uJ"], "slice energy", t)
        for kind in since:
            require((served[kind], requested[kind]) == (e[kind+"_served"], e[kind+"_requested"]),
                    "epoch traffic", ms)
        if not legacy:
            require(alarms["job"] == e["job_stalls"] and alarms["weak"] == e["weak_stalls"]
                    and served["ai"] == grant, "epoch alerts or grant", ms)
        denied = denied + 1 if e["Q"] and not served["ai"] else 0
        require(e["denied"] == denied and e["stall"] == (denied == 100), "queue wait", ms)
        require(0 <= served["ai"] <= grant and e["wasted"] == actual - sum(served.values())
                and e["energy_uJ"] == spend and e["over_actual"] == (spend > cap), "ledger", ms)
        energy.append(spend)

    ai_rows, frames = [], defaultdict(list)
    require(len(raw["jobs"]) == len(jobs), "lost job", key, p)
    for name, observed in zip(jobs, raw["jobs"]):
        j = jobs[name]
        if j["kind"] == "ai":
            j.update(diagnostics(j, service[name], len(events)*3, expected, ai_rows))
        else:
            frames[j["deadline3"]].append(j)
        for field, value in j.items():
            if not legacy or field in observed:
                require(observed[field] == value, key, p, name, field, value, observed[field])
    if not legacy:
        for label in expected:
            require(reported[label] == {t: sorted(ids) for t, ids in expected[label].items()},
                    "incorrect alert times", key, p, label)

    last = max((j["done3"] or len(trace["supply"])*3 for j in jobs.values()), default=0)
    require(len(events) == max(deadline, (last+2)//3), "drain cutoff", key, p)
    lat, misses = [], 0
    for due, group in frames.items():
        if any(j["left"] for j in group):
            misses += 1
            continue
        finish = max(j["done3"] for j in group)
        lat.append(finish - min(j["release3"] for j in group))
        misses += finish > due
    ai_lat = [j["done3"] - j["release3"] for j in ai_rows if not j["left"]]
    waits = [j["first3"] - j["release3"] for j in ai_rows if j["first3"]]
    ai_total = sum(j["window_served"] for j in ai_rows)
    window = sum(energy[:deadline])
    total = sum(energy)
    excess = [n-cap for n in energy if n > cap]
    fg_left = sum(j["left"] for j in jobs.values() if j["kind"] == "fg")
    ai_left = sum(j["left"] for j in ai_rows)
    summary = dict(fg_frames=len(frames), fg_done=len(lat), fg_misses=misses,
                   p99_3=p99(lat), p99_ms=p99(lat)/3 if lat else None, fg_left=fg_left, ai_left=ai_left,
                   complete=int(not (ai_left or fg_left)), ai_window=ai_total,
                   ai_done_window=sum(j["credits"] == j["window_served"] for j in ai_rows),
                   ai_p99_3=p99(ai_lat), ai_done=len(ai_lat), ai_max_first3=max(waits, default=None),
                   min_ai_fraction=min((j["window_served"]/j["credits"] for j in ai_rows), default=None),
                   max_gap3=max((j["max_gap3"] for j in ai_rows), default=None),
                   job_stalls=sum(j["job_stalls"] for j in ai_rows),
                   weak_stalls=sum(j["weak_stalls"] for j in ai_rows),
                   underserved_windows=sum(j["underserved_windows"] for j in ai_rows),
                   over_epochs=len(excess), peak_uJ=max(energy), excess_uJ=sum(excess),
                   max_excess_uJ=max(excess, default=0), base_excess=impossible,
                   energy_uJ=total, window_uJ=window, drain_ms=len(energy)-deadline,
                   ai_credits_per_window_J=ai_total*1e6/window,
                   common_uJ=total+(len(trace["supply"])-len(energy))*5500,
                   peak_C=max([cfg["initial_j_C"]] + [e["Tj_C"] for e in events]),
                   hold_epochs=sum(e["hold"] for e in events), fault_epochs=sum(e["fault"] for e in events))
    report = summary.copy()
    if legacy:
        for field in ("ai_max_first3", "min_ai_fraction", "max_gap3", "job_stalls",
                      "weak_stalls", "underserved_windows"):
            report[field] = None
    require(report == raw["score"], key, p, "score disagreement", report, raw["score"])
    for field in ("energy_uJ", "ai_window", "window_uJ", "over_epochs", "fg_left", "ai_left",
                  "complete", "ai_done", "drain_ms", "peak_C"):
        require(summary[field] == raw["metrics"][field], key, p, field)
    summary.update(ai_jobs=len(ai_rows), ai_requested=sum(j["credits"] for j in ai_rows),
                   fg_requested=sum(j["credits"] for group in frames.values() for j in group),
                   max_weak3=max((j["max_weak3"] for j in ai_rows), default=None),
                   ai_min_100ms=min((j["min_100ms"] for j in ai_rows if j["min_100ms"] is not None),
                                    default=None), queue_stalls=sum(e["stall"] for e in events),
                   waits_source="inferred FIFO" if legacy else "slice allocations",
                   progress_pass=int(not any(summary[f] for f in ("job_stalls", "weak_stalls",
                                                                  "underserved_windows"))))
    return summary, ai_rows


def check_trace(item):
    folder, key, locked = item
    data = (folder / "a" / f"{key}.json").read_bytes()
    require(digest(data) == locked and data == (folder / "b" / f"{key}.json").read_bytes(), key)
    trace = json.loads(data)
    rows, jobs, hashes = [], [], []
    for p in POLICIES:
        name = f"{key}-{p}.json"
        a, b = [(folder / i / name).read_bytes() for i in "ab"]
        require(a == b, name, "clean reruns differ")
        raw = json.loads(a)
        prefix = (raw["events"][:CUT], raw.get("slices", [])[:CUT*3])
        require(raw["prefix_hash"] == digest(encode(prefix)), "prefix")
        stamp = dict(scenario=key.split("-")[0], seed=trace["seed"], policy=p)
        stats, individuals = inspect(key, p, trace, raw)
        rows.append(dict(**stamp, **stats))
        jobs.extend(dict(**stamp, **j) for j in individuals)
        hashes.append(dict(log=name, input_sha256=locked, clean_a=digest(a), clean_b=digest(b),
                           prefix541=raw["prefix_hash"], changed=raw["changed_hash"]))
    print(key, "matched and reconciled", flush=True)
    return rows, jobs, hashes


def save(path, rows):
    with path.open("w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def collect(folder, dest):
    locked = json.loads((HERE / "traces.json").read_bytes())
    rows, jobs, hashes = [], [], []
    with ProcessPoolExecutor(4) as pool:
        for group, records, digests in pool.map(check_trace, [(folder, k, h) for k,h in locked.items()]):
            rows.extend(group)
            jobs.extend(records)
            hashes.extend(digests)
    dest.mkdir(parents=True, exist_ok=True)
    save(dest / "runs.csv", rows)
    save(dest / "ai_jobs.csv", jobs)
    save(dest / "hashes.csv", hashes)
    print(len(rows), "identical log pairs and independently reconciled summaries")
    print(sum(r["drain_ms"]+1000 for r in rows), "epochs per pass")
    return rows


def compare(b, d):
    require(all(b[k] == d[k] for k in ("scenario", "seed", "fg_frames", "ai_jobs",
                                        "fg_requested", "ai_requested")), "unequal work")
    ok = bool(b["complete"] and d["complete"] and b["ai_window"] and b["p99_3"] and d["p99_3"])
    row = dict(scenario=b["scenario"], seed=b["seed"], baseline=b["policy"], eligible=int(ok))
    for k in ("ai_window", "ai_done_window", "ai_p99_3", "p99_3", "fg_misses", "energy_uJ",
              "common_uJ", "over_epochs", "job_stalls", "weak_stalls", "underserved_windows"):
        row["base_" + k], row["candidate_" + k] = b[k], d[k]
    gain = Fraction(d["ai_window"], b["ai_window"]) - 1 if ok else None
    ratio = Fraction(d["p99_3"], b["p99_3"]) if ok else None
    miss = Fraction(d["fg_misses"] - b["fg_misses"], b["fg_frames"])
    delta = d["energy_uJ"] - b["energy_uJ"]
    fixed = dict(ai=ok and gain >= Fraction(1,10), tail=ok and ratio <= Fraction(21,20),
                 miss=miss <= Fraction(1,200), energy=delta <= 0)
    strict = dict(ai=ok and gain >= 0, tail=ok and ratio <= 1, miss=miss <= 0, energy=delta <= 0)
    gate = fixed if b["policy"] == "fixed" else strict
    tied_or_better = ok and gain <= 0 and ratio >= 1 and miss >= 0 and delta >= 0
    return dict(**row, ai_gain_pct=float(gain*100) if ok else None,
                tail_ratio=float(ratio) if ok else None,
                miss_delta_pp=float(miss*100), energy_delta_uJ=delta,
                common_delta_uJ=d["common_uJ"]-b["common_uJ"],
                ai_done_delta=d["ai_done_window"]-b["ai_done_window"],
                ai_p99_delta3=d["ai_p99_3"]-b["ai_p99_3"] if ok else None,
                ai_pass=int(gate["ai"]), tail_pass=int(gate["tail"]), miss_pass=int(gate["miss"]),
                energy_pass=int(gate["energy"]), four_pass=int(ok and all(gate.values())),
                failed=",".join(([k for k,v in gate.items() if not v] if ok else ["eligibility"])),
                base_no_worse=int(tied_or_better), candidate_progress_pass=d["progress_pass"],
                candidate_cap_pass=int(d["over_epochs"] == 0))


def paired(rows, dest):
    indexed = defaultdict(dict)
    for r in rows:
        indexed[r["scenario"], r["seed"]][r["policy"]] = r
    comparisons = [compare(group[p], group["d15_02"]) for group in indexed.values()
                   for p in POLICIES if p not in ("fg", "d15_02")]
    save(dest / "pairs.csv", comparisons)
    buckets = defaultdict(list)
    for row in comparisons:
        buckets[row["scenario"], row["baseline"]].append(row)
    ranges = []
    for (scenario, policy), pairs in buckets.items():
        for field in ("ai_gain_pct", "tail_ratio", "miss_delta_pp", "energy_delta_uJ",
                      "common_delta_uJ", "ai_done_delta", "ai_p99_delta3"):
            values = [x[field] for x in pairs if x["eligible"]]
            ranges.append(dict(scenario=scenario, baseline=policy, metric=field,
                               eligible=len(values), low=min(values, default=None),
                               median=median(values) if values else None, high=max(values, default=None)))
    save(dest / "ranges.csv", ranges)


def audit(folder, dest):
    paired(collect(folder, dest), dest)
