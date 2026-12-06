def page_records(records, after=None, limit=2):
    rows = sorted(records, key=lambda row: row["tick"])
    if after is not None:
        rows = [row for row in rows if row["tick"] > after[0]]
    items = rows[:limit]
    return items, (items[-1]["tick"], items[-1]["id"]) if items else None
