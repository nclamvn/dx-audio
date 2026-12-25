"""Exploratory one-worker check of the CPU sensitivity to concurrency."""
import csv
import sys
from pathlib import Path
from bench import paired, read, check, sha, MANIFEST

if __name__=="__main__":
    root = Path(sys.argv[1]).resolve()
    folder = root/"serial"
    folder.mkdir(exist_ok=False)
    sources = root/"data/panel.csv"
    check(sha(sources)==MANIFEST,"panel")
    records = zip(read(sources)[5::10],read(root/"jxl/results.csv")[5::10],
                  read(root/"dxj/results.csv")[5::10],strict=True)
    with (folder/"serial.csv").open("x",newline="") as stream:
        for i,row in enumerate(records):
            result = paired((root,folder,*row))
            if i==0:
                writer = csv.DictWriter(stream,list(result),lineterminator="\n")
                writer.writeheader()
            writer.writerow(result)
