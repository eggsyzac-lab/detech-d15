"""Validate rolling.csv independently with per-credit end times and binary searches."""
from bisect import bisect_right
from collections import defaultdict
import csv
import json
from pathlib import Path

from phase2.engine import run
from phase2.workloads import generate
from phase2.validation.freeze import digest, encode
from .rolling import Allocator

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]


def check(condition, *detail):
    if not condition:
        raise ValueError(detail)


def verify_run(trace, result, rolling):
    jobs = {j["id"]: j for j in trace["jobs"] if j["kind"] == "ai"}
    arrivals = defaultdict(list)
    for job in jobs.values():
        arrivals[job["release3"]].append(job.copy())
    stamps = {key: [] for key in jobs}
    alloc = Allocator()
    log = []
    for t, s in enumerate(result["slices"]):
        count = s["ai_served"]
        pieces = alloc.step(t, arrivals[t], count) if rolling else s["ai_alloc"]
        check(s["t3"] == t and sum(n for _, n in pieces) == count, "dispatch", t)
        log.append(pieces)
        for key, n in pieces:
            check(type(n) is int and n > 0 and key in jobs
                  and jobs[key]["release3"] <= t
                  and len(stamps[key]) + n <= jobs[key]["credits"], "transfer", t, key)
            if rolling:
                # Derive rank from the full credit history at the first and
                # last payment in this run. Only this job's rank can increase.
                for offset in {0, n-1}:
                    ranks = []
                    for name, row in jobs.items():
                        age = len(stamps[name]) + (offset if name == key else 0)
                        born = row["release3"]
                        if born <= t and age < row["credits"]:
                            oldest = (born if age < 64 else stamps[name][age-64]
                                      if age-64 < len(stamps[name]) else t+1)
                            ranks.append((oldest, born, name))
                    selected = min(ranks) if min(ranks)[0] <= t-96 else min(ranks, key=lambda r: r[1:])
                    check(key == selected[2], "incorrect credit order", key, t, offset)
            stamps[key].extend([t+1]*n)

    waits, elapsed, windows, gaps, milestones = [], [], [], [], []
    end = trace["config"]["window_ms"]*3
    for key, seq in stamps.items():
        start = jobs[key]["release3"]
        check(len(seq) == jobs[key]["credits"], "incomplete job", key)
        waits.append(seq[0]-start)
        elapsed.append(seq[-1]-start)
        for steps, target in ((sorted(set(seq)), gaps), (seq[63::64]+[seq[-1]], milestones)):
            target.extend(b-a-1 for a, b in zip([start]+steps, steps))
        windows.extend(bisect_right(seq, t) - bisect_right(seq, t-300)
                       for t in range(start+300, seq[-1]))
    return dict(ai_window=sum(bisect_right(s, end) for s in stamps.values()),
                ai_done_window=sum(s[-1] <= end for s in stamps.values()), ai_done=len(stamps),
                ai_max_first3=max(waits), ai_p99_3=sorted(elapsed)[(99*len(elapsed)-1)//100],
                max_gap3=max(gaps), job_stalls=sum(g >= 300 for g in gaps),
                weak_stalls=sum(g >= 300 for g in milestones), intervals=len(windows),
                min_100ms=min(windows, default=None), underserved_windows=sum(n < 64 for n in windows),
                alloc_hash=digest(encode(log)))


def verify():
    for manifest in (HERE / "freeze.sha256", HERE.parent / "candidate.sha256",
                     HERE.parent / "protocol.sha256"):
        for line in manifest.read_text(encoding="utf-8").splitlines():
            expected, name = line.split("  ")
            buf = (ROOT / name).read_bytes()
            check(expected in (digest(buf), digest(buf.replace(b"\r\n", b"\n"))), name)
    with (ROOT / "results/phase2/rolling.csv").open(encoding="utf-8", newline="") as f:
        recorded = list(csv.DictReader(f))
    index = 0
    for group, path in (("fresh", HERE / "inputs.json"),
                        ("regression", HERE.parent / "validation/traces.json")):
        manifest = json.loads(path.read_bytes())
        for key, locked in manifest.items():
            scenario, seed = key.split("-")
            trace = generate(scenario, int(seed))
            check(digest(encode(trace)) == locked, key)
            result = run(trace, "d15_02")
            energy = [3500+e["aux_uJ"]+e["leak_uJ"]+5*e["fg_served"]+8*e["ai_served"]
                      for e in result["events"]]
            over = sum(n > 15000 for n in energy)
            late = {j["deadline3"] for j in result["jobs"]
                    if j["kind"] == "fg" and j["done3"] > j["deadline3"]}
            check(all(not j["left"] for j in result["jobs"]), key, "incomplete")
            for policy in ("d15_02", "rolling"):
                audit = verify_run(trace, result, policy == "rolling")
                passed = not (over or audit["job_stalls"] or audit["underserved_windows"])
                row = dict(group=group, scenario=scenario, seed=seed, policy=policy,
                           over_epochs=over, energy_uJ=sum(energy), fg_misses=len(late),
                           **audit, passed=int(passed))
                check({k: str(v) if v is not None else "" for k, v in row.items()} == recorded[index],
                      key, policy, row, recorded[index])
                index += 1
        print(group, len(manifest), "pairs verified")
    check(index == len(recorded) == 64, "missing or extra entries")


if __name__ == "__main__":
    verify()
