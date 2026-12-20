"""Deterministic synthetic inputs. The staged case keeps the mixed clock and workload."""
from d15 import trace


def generate(scenario, seed):
    staged = scenario == "staged"
    tr = trace.generate({"scenario": "mixed" if staged else scenario}, seed)
    if staged:
        jobs = []
        for job in tr["jobs"]:
            if job["kind"] == "ai":
                jobs.append(job)
                continue
            front = job["credits"] * 3 // 5
            jobs.append(dict(job, id=job["id"] + "a", credits=front))
            jobs.append(dict(job, id=job["id"] + "b", credits=job["credits"] - front,
                             release3=job["release3"] + 23))
        tr["jobs"] = sorted(jobs, key=lambda j: (j["release3"], j["id"]))
    trace.validate(tr)
    return tr
