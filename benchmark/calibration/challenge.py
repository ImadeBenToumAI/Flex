"""Add the predefined third task if the initial calibration saturates."""
import argparse
import random

from calibration.run import CHECKS, ROOT, SCHEDULE_SEED, read_config, work
from runtime.runner import atomic_json, now

CASES = {
    "ordering": """from cursor import page_records
rows = [{'tick':1,'id':3,'visible':True}, {'tick':1,'id':2,'visible':False}, {'tick':1,'id':1,'visible':True}]
items, _ = page_records(rows)
assert [row['id'] for row in items] == [1,3]
""",
    "pagination": """from cursor import page_records
rows = [{'tick':1,'id':1,'visible':True}, {'tick':1,'id':2,'visible':True}, {'tick':2,'id':3,'visible':True}]
items, cursor = page_records(rows, (1,1), 1)
assert [row['id'] for row in items] == [2] and cursor == (1,2)
""",
    "absent_cursor": """from cursor import page_records
rows = [{'tick':1,'id':7,'visible':True}, {'tick':-2,'id':9,'visible':True}, {'tick':1,'id':5,'visible':True}, {'tick':3,'id':11,'visible':False}]
before = [dict(row) for row in rows]
items, cursor = page_records(rows, (1,6), 2)
assert [row['id'] for row in items] == [7] and cursor is None and rows == before
""",
    "zero_and_last": """from cursor import page_records
rows = [{'tick':-1,'id':1,'visible':False}, {'tick':0,'id':2,'visible':True}]
assert page_records(rows, limit=0) == ([],None)
assert page_records(rows, limit=1) == ([rows[1]],None)
assert page_records(rows, (4,1), 3) == ([],None)
""",
}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--model", default="qwen3:8b")
    parser.add_argument("--digest", default="500a1f067a9f")
    arguments = parser.parse_args()
    CHECKS["cursor"] = CASES
    config, version = read_config(arguments.model, arguments.digest)
    arms = list("ABCD")
    random.Random(SCHEDULE_SEED + 2).shuffle(arms)
    folder = ROOT / "runs" / ("extension-" + now().replace(":", "").replace(".", ""))
    folder.mkdir()
    atomic_json(folder / "campaign.json", {**config.__dict__, "ollama": version,
                "temperature": 0.3, "schedule_seed": SCHEDULE_SEED + 2,
                "schedule": [["cursor", arm] for arm in arms]})
    print(folder, flush=True)
    for position, arm in enumerate(arms, 1):
        info = work("cursor", arm, folder / f"{position:02}-cursor-{arm}", config, SCHEDULE_SEED + 2)
        print(position, "cursor", arm, info["status"], info["passed"],
              f'{info["wall_seconds"]:.1f}s', flush=True)


if __name__ == "__main__":
    main()
