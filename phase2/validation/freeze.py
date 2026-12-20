"""Commit or verify the D15-02 exogenous input manifest, without running policies."""

import argparse
from hashlib import sha256
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT))
SEEDS_SHA256 = "84c906af525603af606adb5ef76de1ce328a0c54f1100ab7fabfe0c8131a4937"


def encode(obj):
    return (json.dumps(obj, sort_keys=True, separators=(",", ":"), allow_nan=False) + "\n").encode()


def digest(buf):
    return sha256(buf).hexdigest()


def inputs():
    from d15.trace import generate

    data = (HERE / "seeds.json").read_bytes().replace(b"\r\n", b"\n")
    if digest(data) != SEEDS_SHA256:
        raise ValueError("Changed seed list")
    seeds = json.loads(data)
    if len(set(sum(seeds.values(), []))) != 20 or any(len(row) != 5 for row in seeds.values()):
        raise ValueError("Expected twenty distinct held-out seeds")
    for scenario, group in seeds.items():
        for seed in group:
            if scenario == "staged":
                from phase2.workloads import generate as staged
                trace = staged(scenario, seed)
            else:
                trace = generate({"scenario": scenario}, seed)
            if trace["seed"] != seed or not trace["jobs"] or not trace["supply"]:
                raise ValueError(f"Incomplete input {scenario} / {seed}")
            yield f"{scenario}-{seed}", trace


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--freeze", action="store_true", help="Create the initial manifest once")
    args = parser.parse_args()
    digests = {key: digest(encode(trace)) for key, trace in inputs()}
    if len(digests) != 20 or len(set(digests.values())) != 20:
        raise ValueError("Expected twenty distinct inputs")
    path = HERE / "traces.json"
    if args.freeze:
        with path.open("xb") as f:
            f.write((json.dumps(digests, sort_keys=True, indent=2) + "\n").encode())
    if digests != json.loads(path.read_bytes()):
        raise ValueError("Trace hashes differ from frozen manifest")
    print(len(digests), "trace hashes checked. Manifest SHA-256 (LF)",
          digest(path.read_bytes().replace(b"\r\n", b"\n")))


if __name__ == "__main__":
    main()
