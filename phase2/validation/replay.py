"""Isolated D15-02 production and replay. The independent reader is audit.py."""
import argparse
from concurrent.futures import ThreadPoolExecutor
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory

from freeze import ROOT, HERE, inputs, digest, encode

CANDIDATE = "3b04c081fc2878ef81b1283b184a62214abb29948267c3453d987087e053e713"
POLICIES = ("legacy", "fg", "fixed", "floor", "reclaim", "priority", "d15", "fifo", "d15_02")
CUT = 541


def require(cond, *msg):
    if not cond:
        raise ValueError(msg)


def stage(path):
    manifest = ROOT / "phase2/candidate.sha256"
    require(digest(manifest.read_bytes().replace(b"\r\n", b"\n")) == CANDIDATE, "revision")
    for inventory in (manifest, ROOT / "phase2/protocol.sha256"):
        for line in inventory.read_text(encoding="utf-8").splitlines():
            expected, name = line.split("  ")
            buf = (ROOT / name).read_bytes()
            require(expected in (digest(buf), digest(buf.replace(b"\r\n", b"\n"))), name)
            if name.endswith((".py", ".json")):
                (path / name).parent.mkdir(parents=True, exist_ok=True)
                (path / name).write_bytes(buf)
    (path / "phase2/validation/replay.py").write_bytes((HERE / "replay.py").read_bytes())


def worker(out, shard):
    from d15.sim import run as old
    from phase2.engine import run
    from phase2.analysis import score

    locked = json.loads((HERE / "traces.json").read_bytes())
    for i, (key, trace) in enumerate(inputs()):
        canonical = encode(trace)
        require(digest(canonical) == locked.pop(key), key, "input changed")
        if i % 2 != shard:
            continue
        (out / f"{key}.json").write_bytes(canonical)
        variant = json.loads(canonical)
        for j in variant["jobs"]:
            if j["release3"] >= CUT * 3:
                j["credits"] += 1507
        for s in variant["supply"][CUT:]:
            s["A"] = s["A"] * 9 // 10
        require(trace["jobs"] != variant["jobs"] and trace["supply"][CUT] != variant["supply"][CUT],
                "missing future perturbations")
        for p in POLICIES:
            def produce(t):
                return old(t, "d15") if p == "legacy" else run(t, p)
            r = produce(json.loads(canonical))
            altered = produce(json.loads(encode(variant)))
            def prefix(obj):
                return (obj["events"][:CUT], obj.get("slices", [])[:CUT*3])
            require(prefix(r) == prefix(altered), key, p, "prefix changed")
            require(r["events"][CUT]["A"] != altered["events"][CUT]["A"], "mutation absent")
            r["score"] = score(trace, r)
            r["prefix_hash"] = digest(encode(prefix(r)))
            r["changed_hash"] = digest(encode(altered))
            (out / f"{key}-{p}.json").write_bytes(encode(r))
        print(out.name, key, "nine policies checked", flush=True)
    require(not locked, "incomplete manifest")


def clean(shard):
    out, part = shard
    with TemporaryDirectory() as tmp:
        stage(Path(tmp))
        subprocess.run([sys.executable, "-I", "-B", "-S", "-c",
                        "import sys;sys.path.insert(0,'phase2/validation');"
                        "import replay; replay.worker(replay.Path(sys.argv[1]),int(sys.argv[2]))",
                        str(out.resolve()), str(part)], cwd=tmp, check=True)


def reproduce(folder):
    folder.mkdir(parents=True, exist_ok=False)
    targets = [folder / "a", folder / "b"]
    for d in targets:
        d.mkdir()
    # Two source-only processes per pass. Disjoint shards split the trace list.
    with ThreadPoolExecutor(4) as pool:
        list(pool.map(clean, [(d, k) for d in targets for k in range(2)]))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--keep", type=Path, help="New directory for raw logs")
    parser.add_argument("--out", type=Path, default=ROOT / "results/phase2/validation")
    args = parser.parse_args()
    from audit import audit
    with TemporaryDirectory() as tmp:
        folder = args.keep or Path(tmp) / "logs"
        reproduce(folder)
        audit(folder, args.out)
