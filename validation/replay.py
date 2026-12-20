"""Produce deterministic raw JSON in two clean copies of the frozen input set."""
import argparse
from copy import deepcopy
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory

from freeze import digest, encode, inputs, ROOT

CANDIDATE = "18df58741b0839bad7a328f633fee329dd840e23c586f1f60620046ccd33f9b9"
POLICIES = ("fg", "fixed", "greedy", "floor", "d15")
CUT = 491  # 491 entire epochs precede the altered input


def check(flag, *detail):
    if not flag:
        raise ValueError(detail)


def prepare(path):
    """Admit only checked source files, data and the validation harness."""
    src = ROOT / "reviews/candidate.sha256"
    check(digest(src.read_bytes().replace(b"\r\n", b"\n")) == CANDIDATE, "revision")
    for inventory in ("reviews/candidate.sha256", "reviews/plan.sha256"):
        for entry in (ROOT / inventory).read_text(encoding="utf-8").splitlines():
            expected, name = entry.split("  ")
            data = (ROOT / name).read_bytes()
            check(digest(data) == expected or
                  digest(data.replace(b"\r\n", b"\n")) == expected, "hash", name)
            if name.startswith(("d15/", "validation/", "configs/")):
                (path / name).parent.mkdir(parents=True, exist_ok=True)
                (path / name).write_bytes(data)
    for script in ("freeze.py", "replay.py"):
        (path / "validation" / script).write_bytes((ROOT / "validation" / script).read_bytes())


def worker():
    # This is the only process that imports the production simulation.
    from d15.sim import run
    expected = json.loads((ROOT / "validation/traces.json").read_bytes())
    out = ROOT / "raw"
    out.mkdir()
    for key, trace in inputs():
        raw = encode(trace)
        check(digest(raw) == expected.pop(key), key, "trace changed")
        (out / f"{key}.json").write_bytes(raw)
        variant = deepcopy(trace)
        for j in variant["jobs"]:
            if j["release3"] >= CUT * 3:
                j["credits"] *= 2
        for s in variant["supply"][CUT:]:
            s["A"] //= 2
        check(variant["jobs"] != trace["jobs"] and
              variant["supply"][CUT] != trace["supply"][CUT], key, "weak mutation")
        for policy in POLICIES:
            baseline = run(json.loads(raw), policy)
            changed = run(deepcopy(variant), policy)
            lhs, rhs = baseline["events"], changed["events"]
            check(lhs[:CUT] == rhs[:CUT], key, policy, "prefix changed")
            check(lhs[CUT]["A"] != rhs[CUT]["A"], key, policy, "mutation absent")
            # Physical supply is unknown even for the current tick at admission.
            for field in ("grant", "hold", "reduce", "fault", "infeasible", "over", "D", "N", "B"):
                check(lhs[CUT][field] == rhs[CUT][field], key, policy, field, "anticipation")
            baseline["prefix_hash"] = digest(encode(lhs[:CUT]))
            baseline["changed_suffix_hash"] = digest(encode(rhs[CUT:]))
            (out / f"{key}-{policy}.json").write_bytes(encode(baseline))
    check(not expected, "missing traces")


def reproduce(store):
    store.mkdir(parents=True, exist_ok=False)
    for idx in ("a", "b"):
        with TemporaryDirectory() as tmp:
            clean = Path(tmp)
            prepare(clean)
            subprocess.run([sys.executable, "-I", "-B", "-S", "-c",
                            "import sys;sys.path.insert(0,'validation');"
                            "import replay; replay.worker()"], cwd=clean, check=True)
            target = store / idx
            target.mkdir()
            for f in (clean / "raw").iterdir():
                (target / f.name).write_bytes(f.read_bytes())
            print("Completed clean pass", idx, flush=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--keep", type=Path, help="New directory for both sets of raw logs")
    parser.add_argument("--out", type=Path, default=ROOT / "results/validation")
    args = parser.parse_args()
    from audit import audit
    with TemporaryDirectory() as tmp:
        folder = args.keep or Path(tmp) / "replay"
        reproduce(folder)
        audit(folder, args.out)
