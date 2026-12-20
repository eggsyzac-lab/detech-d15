"""Read published summaries only. Do not re-run any validation simulation."""
import csv
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2] / "results/phase2"


def compare():
    with (ROOT/"validation/runs.csv").open(encoding="utf-8") as f:
        data = {(r["scenario"], r["seed"], r["policy"]): r for r in csv.DictReader(f)}
    assert len(data) == 180
    rows = []
    for s, seed, p in sorted(data):
        if p not in ("priority", "legacy", "reclaim", "d15", "floor", "fixed", "fifo"):
            continue
        b, c = data[s, seed, p], data[s, seed, "d15_02"]
        assert b["complete"] == c["complete"] == "1"
        assert all(b[k] == c[k] for k in ("ai_requested", "fg_requested", "ai_jobs", "fg_frames"))
        fields = ("fg_misses", "p99_3", "ai_window", "ai_done_window", "ai_p99_3",
                  "energy_uJ", "common_uJ", "job_stalls", "weak_stalls", "underserved_windows",
                  "over_epochs")
        d = {k: int(c[k])-int(b[k]) for k in fields}
        # Positive signed advantage favors comparator. Require a strict difference.
        v = [d["fg_misses"], d["p99_3"], -d["ai_window"], d["energy_uJ"]]
        w = v + [-d["ai_done_window"], d["ai_p99_3"], d["job_stalls"], d["weak_stalls"],
                 d["underserved_windows"], d["over_epochs"]]
        rows.append(dict(scenario=s, seed=seed, comparator=p, **d,
                         comparator_better_four=int(min(v)>=0 and max(v)>0),
                         comparator_better_ten=int(min(w)>=0 and max(w)>0)))
    with (ROOT/"critique/comparisons.csv").open("w", newline="", encoding="utf-8") as f:
        out = csv.DictWriter(f, fieldnames=rows[0].keys(), lineterminator="\n")
        out.writeheader()
        out.writerows(rows)
    for p in ("legacy","priority","reclaim","d15","floor","fixed","fifo"):
        g = [r for r in rows if r["comparator"] == p and r["scenario"] in ("mixed", "render")]
        print(p, "candidate differences [lower, equal, higher]")
        for k in fields:
            print(k, [sum(((r[k]>0)-(r[k]<0)) == sign for r in g) for sign in (-1,0,1)])
        print("comparator wins 4/10", *(sum(r[k] for r in g) for k in
                                        ("comparator_better_four","comparator_better_ten")))


if __name__ == "__main__":
    compare()
