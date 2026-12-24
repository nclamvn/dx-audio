"""Reproduce DX-Audio results using only verified local MP3 inputs."""
import argparse
import csv
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parent
DATA = ROOT / "benchmark"
METHODS = ("packMP3", "V1", "V2")


def digest(b):
    return hashlib.sha256(b).hexdigest()


def verify_sources():
    for tag, base in (("V1", ROOT / "v1"), ("V2", ROOT)):
        for line in (ROOT / (tag + ".sha256")).read_text().splitlines():
            expected, name = line.split("  ", 1)
            if digest((base / name).read_bytes()) != expected:
                raise ValueError(f"Changed source {base / name}")


def load():
    items = json.loads((DATA / "tracks.json").read_text(encoding="utf-8"))
    with (DATA / "results.csv").open(encoding="utf-8", newline="") as f:
        rows = list(csv.DictReader(f))
    refs = {(r["id"], r["method"]): r for r in rows}
    if len(items) != 10 or len({t["sha256"] for t in items}) != 10 or len(rows) != len(refs) or len(rows) != 30:
        raise ValueError("Expected ten distinct tracks and thirty unique reference rows")
    for t in items:
        if t["license"] != "CC0" or t["role"] != "external":
            raise ValueError("Unexpected track in reference set")
        for method in METHODS:
            r = refs[t["id"], method]
            if not (r["status"] == "PASS" and int(r["different_bytes"]) == 0
                    and t["sha256"] == r["sha256"] == r["restored_sha256"]
                    and t["bytes"] == int(r["input_bytes"]) == int(r["restored_bytes"])):
                raise ValueError(f"Invalid reference row for {t['id']} {method}")
    return items, refs


def run(*args, data=None):
    return subprocess.run(args, input=data, check=True, timeout=900, stdout=subprocess.PIPE,
                          cwd=ROOT).stdout


def trial(source, method, ref):
    with tempfile.TemporaryDirectory() as folder:
        root = Path(folder)
        original, packed, restored = root / "input.mp3", root / "encoded", root / "out.mp3"
        original.write_bytes(source)
        if method == "packMP3":
            cmd = [str(ROOT / "v1/packMP3"), "-np", "-"]
            packed.write_bytes(run(*cmd, data=source))
            restored.write_bytes(run(*cmd, data=packed.read_bytes()))
        else:
            cli = "v1/dx.py" if method == "V1" else "v2/codec.py"
            run(sys.executable, cli, "pack", original, packed)
            run(sys.executable, cli, "unpack", packed, restored)
        result, stream = restored.read_bytes(), packed.read_bytes()
        run("cmp", str(original), str(restored))
        if source != result or digest(result) != ref["restored_sha256"]:
            raise ValueError("Recovered MP3 differs from reference")
        if len(stream) != int(ref["stored_bytes"]) or digest(stream) != ref["packed_sha256"]:
            raise ValueError("Lossless round trip, but encoded stream differs from reference")
        return len(stream)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--inputs", type=Path, help="Local MP3 directory. Omit to audit archived results only.")
    p.add_argument("--track", help="Select one track by its ID")
    args = p.parse_args()
    verify_sources()
    tracks, refs = load()
    if args.track:
        tracks = [t for t in tracks if t["id"] == args.track]
        if not tracks:
            p.error("No such track in benchmark/tracks.json")
    if args.inputs:
        payloads = {}
        for t in tracks:
            path = args.inputs / (t["id"] + ".mp3")
            if not path.is_file() or digest(path.read_bytes()) != t["sha256"]:
                p.error(f"Missing or incorrect input {path}")
            payloads[t["id"]] = path.read_bytes()
        for script in (["v1/make.sh", "packMP3"], ["v1/make.sh"], ["v2/make.sh"]):
            run("bash", *script)
    print("Reproducing from MP3 files" if args.inputs else "Auditing archived results only")
    total = sum(t["bytes"] for t in tracks)
    for method in METHODS:
        size = 0
        for track in tracks:
            key = track["id"]
            ref = refs[key, method]
            if args.inputs:
                size += trial(payloads[key], method, ref)
                print(f"PASS {method} {key}", flush=True)
            else:
                size += int(ref["stored_bytes"])
        print(f"{method} {total} -> {size} bytes ({100*(1-size/total):.4f}% saved)")


if __name__ == "__main__":
    main()
