"""Exploratory idle accounting for the 15 archived D15-01 regression pairs only."""
import argparse
import csv
from hashlib import sha256
from io import StringIO
from pathlib import Path
from statistics import median

ROOT = Path(__file__).resolve().parents[2]
INPUT = ROOT / "results/phase2/regression.csv"
OUTPUT = ROOT / "results/phase2/physics/idle.csv"
EXPECTED = "d66738530be29fcd8e5142a5a09ca58f292d884c9014f2d2aaf21a72572ecf2c"
END_MS, HORIZON_MS, WAIT_MS = 1000, 3000, 10
AWAKE, ASLEEP = 5500, 4000  # mW, numerically equal to microjoules per ms
ENTRY, EXIT = 500, 500      # microjoules, both accounted on entry


def tail(row):
    """Dispatch has stopped. Wait for ten complete quiet intervals before gating."""
    if any(int(row[k]) for k in ("fg_left", "ai_left")) or row["complete"] != "1":
        raise ValueError("incomplete work")
    stop = END_MS + int(row["drain_ms"])
    if not END_MS <= stop <= HORIZON_MS:
        raise ValueError("invalid finish")
    own = int(row["energy_uJ"])
    flat = own + AWAKE*(HORIZON_MS-stop)
    if flat != int(row["common_uJ"]):
        raise ValueError("inconsistent idle ledger")
    elapsed = 0
    gated = own
    for _ in range(stop, HORIZON_MS):
        if elapsed == WAIT_MS:
            gated += ENTRY + EXIT
        gated += ASLEEP if elapsed >= WAIT_MS else AWAKE
        elapsed += 1
    sleep_ms = max(0, HORIZON_MS-stop-WAIT_MS)
    if gated != flat - (AWAKE-ASLEEP)*sleep_ms + (ENTRY+EXIT)*bool(sleep_ms):
        raise ValueError("closed form mismatch")
    return dict(finish_ms=stop, sleep_ms=sleep_ms, work_uJ=own, flat_uJ=flat, gated_uJ=gated)


def evaluate():
    content = INPUT.read_bytes().replace(b"\r\n", b"\n")
    if sha256(content).hexdigest() != EXPECTED:
        raise ValueError("expected the archived 30-row regression only")
    pairs = {}
    for row in csv.DictReader(StringIO(content.decode("utf-8"))):
        pairs.setdefault((row["scenario"], row["seed"]), {})[row["policy"]] = tail(row)
    if len(pairs) != 15:
        raise ValueError("unexpected archive size")
    for (case, seed), pair in pairs.items():
        old, new = pair["legacy"], pair["d15_02"]
        lead = old["finish_ms"] - new["finish_ms"]
        gain = old["work_uJ"] - new["work_uJ"]
        if lead <= 0 or min(old["sleep_ms"], new["sleep_ms"]) == 0:
            raise ValueError("this crossover assumes both gated and positive finish lead")
        result = dict(scenario=case, seed=seed)
        for policy, record in pair.items():
            result.update({policy+"_"+key: n for key, n in record.items()})
        for mode, power in (("flat", AWAKE), ("gated", ASLEEP)):
            saving = old[mode+"_uJ"] - new[mode+"_uJ"]
            if saving != gain - power*lead:
                raise ValueError("paired difference mismatch")
            result[mode+"_saving_uJ"] = saving
        yield dict(**result, lead_ms=lead, work_saving_uJ=gain,
                   break_even_W=f"{gain/(1000*lead):.9f}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--write", action="store_true", help="write the sensitivity table")
    args = parser.parse_args()
    rows = list(evaluate())
    out = StringIO()
    table = csv.DictWriter(out, fieldnames=rows[0], lineterminator="\n")
    table.writeheader()
    table.writerows(rows)
    if args.write:
        OUTPUT.parent.mkdir(parents=True, exist_ok=True)
        OUTPUT.write_bytes(out.getvalue().encode())
    elif OUTPUT.read_text(encoding="utf-8") != out.getvalue():
        raise ValueError("idle results differ")
    for label in ("mixed", "render", "noisy", "all"):
        group = [r for r in rows if label in ("all", r["scenario"])]
        print(label, len(group), "pairs")
        for key in ("lead_ms", "flat_saving_uJ", "gated_saving_uJ", "break_even_W"):
            values = [float(r[key]) for r in group]
            print(key, "min/median/max", min(values), median(values), max(values))


if __name__ == "__main__":
    main()
