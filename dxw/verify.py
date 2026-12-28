"""Verify the archived CPU experiment using only the Python standard library."""
import hashlib
import json
import math
from pathlib import Path
import sys
import tempfile
import zipfile

HERE = Path(__file__).resolve().parent
B = HERE / "benchmark"


def require(condition, label):
    if not condition:
        raise ValueError(label)


def validate(data, get_bytes):
    seen = set()
    for line in data.decode().splitlines():
        digest, path = line.split("  ", 1)
        path = path.removeprefix("./")
        require(path not in seen and not Path(path).is_absolute() and ".." not in Path(path).parts, path)
        seen.add(path)
        require(hashlib.sha256(get_bytes(path)).hexdigest() == digest, path)
    return seen


def read_json(name):
    return json.loads((B / name).read_bytes())


def main():
    require(__debug__ and sys.version_info >= (3, 11), "Run Python 3.11+ without -O")
    seen = validate((HERE / "SHA256SUMS").read_bytes(), lambda path: (HERE / path).read_bytes())
    print("Release file hashes checked:", len(seen))
    for name, root in [("Prestudy", "probeDX/"), ("Validation", "DXW5-V6.3-Validation/")]:
        path = HERE / "archives" / f"DXW5-V6.3-{name}.zip"
        with zipfile.ZipFile(path) as z:
            require(len(z.namelist()) == len(set(z.namelist())), "duplicate record")
            records = validate(z.read(root + "SHA256SUMS"), lambda key: z.read(root + key))
            print(name, "files verified:", len(records))
            if name != "Validation":
                continue
            for f in B.iterdir():
                if f.is_file() and f.name != "source.json":
                    require(f.read_bytes() == z.read(root + "stats/" + f.name), f.name)
            require(z.read(root + "DXW5-V6.3.html") == (HERE / "DXW5-V6.3.html").read_bytes(), "report")
            for name in ["protocol.json", "prompts.json", "collect.py"]:
                require(z.read(root + "src/" + name) == (HERE / "src" / name).read_bytes(), name)
            with tempfile.TemporaryDirectory() as tmp:
                tmp = Path(tmp)
                (tmp / "stats").mkdir()
                (tmp / "results").mkdir()
                for key in records:
                    if key.startswith("results/"):
                        require(len(Path(key).parts) == 2, key)
                        (tmp / key).write_bytes(z.read(root + key))
                # Use only the checked-out analysis code. Never execute code from the ZIP.
                sys.path.insert(0, str(HERE / "src"))
                import collect
                collect.R, collect.T = tmp / "results", tmp / "stats"
                actual = {k: collect.summary(k) for k in ["long", "short", "cold", "control", "extended"]}
                actual["layers"] = {k: collect.layers(k) for k in ["q7", "q8", "q14", "llama", "gemma"]}
                require(actual == read_json("analysis.json"), "changed analysis")
                require(len(list(collect.R.glob("extended*.json"))) == 16, "unexpected partial pair")
                for key in ["extended", "short", "cold", "control", "long"]:
                    file = key + ".csv"
                    require((tmp / "stats" / file).read_bytes() == (B / file).read_bytes(), file)
    primary = actual["extended"]
    require((primary["pairs"], primary["checks"], primary["times_target"]) == (8, 16392, 2), "primary")
    storage, proof = read_json("storage.json"), read_json("proof.json")
    pin = {f["name"]: f for f in read_json("source.json")["files"]}
    for part in proof["parts"]:
        f = pin[part["name"]]
        require((f["size"], f["sha256"]) == (part["bytes"], part["sha256"]), part["name"])
    bpw = 8 * storage["file_bytes"] / storage["parameters"]
    require(math.isclose(bpw, storage["file_bpw"]), "bpw")
    print(f'PASS. {bpw:.6f} bits/weight. Decode {primary["decode"]["gain"]:+.2f}%. '
          f'Peak RSS reduction {primary["save_pct"]:.2f}%.')
    print("This checks saved measurements. For a new weight round trip use bash work.sh proof after setup.")


if __name__ == "__main__":
    main()
