"""Replay an authenticated trace set, then compare to the frozen reference."""
import argparse
import csv
import io
import json
import math
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

HERE = Path(__file__).resolve().parent
OLD = HERE.parent / "gate36"
sys.path.insert(0, str(OLD))
import audit as old
from observe import check, digest, names, read, sources, validate

MANIFEST = "20a1080d7a910d341f764b0e3bb81781bd7db831f5c8fdbf44f32b040677b5c8"
COLUMNS = ("field symbols contexts bits causal grid lower upper "
           "raw_mix raw_back rank_mix rank_back").split()


def inputs(folder):
    manifest = OLD / "evidence.sha256"
    check(digest(manifest) == MANIFEST, "changed reference manifest")
    for line in manifest.read_text().splitlines():
        sha, path = line.split(maxsplit=1)
        check(digest(OLD / path) == sha, path)
    ledger = folder / "observed.json"
    check(ledger.read_bytes() == (OLD / "observed.json").read_bytes(), "changed ledger")
    refs, observed = sources(), read(ledger)
    for ref, record in zip(refs, observed, strict=True):
        validate(ref, record)
        trace = folder / (ref["id"] + ".trace")
        count = sum(record["fields"][x]["symbols"] for x in names[1:])
        check(trace.stat().st_size == count * 32 and digest(trace) == record["trace"], trace)
    return refs, observed


def score(path):
    p = subprocess.run([HERE / "build/replay", path], text=True, capture_output=True, timeout=1800)
    check(p.returncode == 0, (path.name, p.stderr[:300]))
    reader = csv.DictReader(io.StringIO(p.stdout))
    check(reader.fieldnames == COLUMNS, "replay schema")
    rows = list(reader)
    check(len(rows) == 32, "replay length")
    for j, row in enumerate(rows, 1):
        check(len(row) == len(COLUMNS) and row["field"] == str(j), path.name)
    print(path.stem, "scored", flush=True)
    return [dict(id=path.stem, name=names[j], **r) for j, r in enumerate(rows, 1)]


def differences(rows, expected):
    check(len(rows) == len(expected) == 576, "wrong number of rows")
    worst = 0.0
    for a, b in zip(rows, expected, strict=True):
        check(list(a) == list(b) == ["id", "name"] + COLUMNS, "schema mismatch")
        for key in ["id", "name"] + COLUMNS[:3]:
            check(a[key] == b[key], (b["id"], b["field"], key))
        for key in COLUMNS[3:]:
            error = abs(float(a[key]) - float(b[key]))
            check(math.isfinite(error) and error <= 1e-6, (b["id"], b["field"], key, error))
            worst = max(worst, error)
    return worst


def compare(refs, records, csv_path):
    actual = old.csvread(csv_path)
    expected = OLD / "scores.csv"
    worst = differences(actual, old.csvread(expected))
    rows = [old.normalize(actual[32*i:32*i+32], o, z)
            for i, (o, z) in enumerate(zip(refs, records, strict=True))]
    prior = read(OLD / "summary.json")
    report = dict(gate="4.0", scope="regression", reference_manifest=MANIFEST,
                  files=len(refs), original_bytes=sum(x["mp3"] for x in refs),
                  differing_bytes=sum(x["different_bytes"] for x in records),
                  verified_trace_digests=len(records), observed_sha256=digest(OLD / "observed.json"),
                  symbols=sum(int(x["symbols"]) for x in actual), rows=len(actual),
                  scores_sha256=digest(csv_path), csv_identical=csv_path.read_bytes()==expected.read_bytes(),
                  max_cell_error_bits=worst)
    for label, section in [("primary", slice(0, 10)), ("secondary", slice(10, 18))]:
        now = old.panel(refs[section], rows[section])
        before = prior[label]
        delta = abs(now["net"] - before["net"])
        check(delta <= .01, label)
        files = []
        for a, b in zip(now["files"], before["files"], strict=True):
            error = abs(a["net"] - b["net"])
            check(a["id"] == b["id"] and error <= .01, b["id"])
            files.append(dict(id=a["id"], estimated_net_bits=a["net"], error_bits=error))
        report[label] = dict(symbols=now["totals"]["symbols"], estimated_net_bits=now["net"],
                             error_bits=delta, files=files)
    return report


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("traces", type=Path)
    cli.add_argument("out", type=Path, help="new output directory")
    cli.add_argument("--jobs", type=int, default=2)
    args = cli.parse_args()
    refs, records = inputs(args.traces)
    args.out.mkdir(parents=True, exist_ok=False)
    paths = [args.traces / (o["id"] + ".trace") for o in refs]
    scores = args.out / "scores.csv"
    with ThreadPoolExecutor(args.jobs) as pool, scores.open("x", newline="") as f:
        writer = csv.DictWriter(f, ["id", "name"] + COLUMNS, lineterminator="\n")
        writer.writeheader()
        for data in pool.map(score, paths):
            writer.writerows(data)
            f.flush()
    report = compare(refs, records, scores)
    (args.out / "regression.json").write_text(json.dumps(report, indent=2, allow_nan=False) + "\n")
    print("PASS", report["rows"], "rows, maximum error", report["max_cell_error_bits"], "bits")


if __name__ == "__main__":
    main()
