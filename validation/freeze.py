"""Hash exogenous inputs independently of the simulator and its summaries."""

import argparse
import hashlib
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
HERE = ROOT / "validation"
SEED_HASH = "ce2111c4d56f5a5e672b85ff24e1bb6dc920ee5e98417770057a1b58d9eae5b7"
sys.path.insert(0, str(ROOT))


def encode(obj):
    return (json.dumps(obj, sort_keys=True, separators=(",", ":"),
                       allow_nan=False) + "\n").encode()


def digest(data):
    return hashlib.sha256(data).hexdigest()


def inputs():
    from d15.trace import generate

    data = (HERE / "seeds.json").read_bytes().replace(b"\r\n", b"\n")
    if digest(data) != SEED_HASH:
        raise ValueError("Seed list changed")
    for scenario, seeds in json.loads(data).items():
        recipe = (ROOT / "configs" / f"{scenario}.json").read_bytes()
        for seed in seeds:
            trace = generate(json.loads(recipe), seed)
            if trace["seed"] != seed or not trace["jobs"] or len(trace["supply"]) != 3000:
                raise ValueError(f"Unexpected trace structure for {scenario} / {seed}")
            yield f"{scenario}-{seed}", trace


def manifest():
    return {k: digest(encode(trace)) for k, trace in inputs()}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--freeze", action="store_true",
                        help="Create the initial manifest once. Default checks it.")
    args = parser.parse_args()
    path = HERE / "traces.json"
    traces = manifest()
    if args.freeze:
        with path.open("xb") as f:
            f.write((json.dumps(traces, sort_keys=True, indent=2) + "\n").encode())
    if traces != json.loads(path.read_bytes()):
        raise ValueError("Frozen exogenous inputs differ from generated inputs")
    print(len(traces), "trace hashes checked. Manifest SHA-256 (LF)",
          digest(path.read_bytes().replace(b"\r\n", b"\n")))


if __name__ == "__main__":
    main()
