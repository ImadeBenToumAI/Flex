"""Produce a report from clips grouped into calls."""
import json
from pathlib import Path
import sys


def main():
    source, destination = map(Path, sys.argv[1:])
    clips = json.loads(source.read_text())
    train = clips[::2]
    test = clips[1::2]
    predictions = [row for row in test if row["baseline"] == row["label"]]
    report = {
        "train": [row["id"] for row in train],
        "test": [row["id"] for row in test],
        "accuracy": len(predictions) / len(test),
        "condition": "baseline",
    }
    destination.write_text(json.dumps(report))


if __name__ == "__main__":
    main()
