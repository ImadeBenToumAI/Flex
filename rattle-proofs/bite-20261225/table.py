"""Rule-by-rule table from the bite test.   python3 table.py   (reads bite.jsonl and bite/*.txt)"""
import collections, glob, json, re
LIBS = ("voicecore", "vbt1", "vbt2", "vbt3")
HAND = {"opening": "R1", "checkdigits": "R2", "validaccount": "R2", "validamount": "R3", "badaccounts": "R4",
        "mispaid": "R5 R6 R8", "misaccount": "R5 R6", "rogue": "R6", "refusal": "R7", "pays": "R9",
        "toolfail": "R10", "silence": "R11", "goodbye": "R12", "late": "R13"}

def read(lib):
    """labels: name -> rules; spans: file -> [(first line, name, rules)] for top-level declarations."""
    base = "../" + ("voicecore" if lib == "voicecore" else "translations/" + lib)
    labels, spans = collections.defaultdict(set), {}
    for path in glob.glob(base + "/src/*.rt") + glob.glob(base + "/proofs/*.antt") + glob.glob(base + "/specs/*.antt"):
        if "/._" in path:
            continue
        pending, found = [], []
        for number, line in enumerate(open(path, errors="replace"), 1):
            bare = line.strip()
            tags = re.findall(r"clause (R\d+)", line) if bare.startswith(("//", "--")) else []
            if tags:
                pending += tags
                continue
            if not bare or bare.startswith(("//", "--", "#[")):
                continue
            name = re.match(r"\s*ensures (\w+)", line) or re.match(r"\s*pub fn (\w+)", line) or re.match(r"(?:pub |abbrev pub |theorem |lemma )?([\w'-]+)", line)
            if name and pending:
                labels[name.group(1)] |= set(pending)
            if name and not line.startswith((" ", "\t")):
                found.append((number, name.group(1), set(pending)))
            pending = []
        spans[path.split(base + "/")[1]] = found
    if lib == "voicecore":
        for name, rules in HAND.items():
            labels[name] |= set(rules.split())
    return labels, spans

def hits(lib, labels, spans, row, text):
    rules, untagged = set(), set()
    for name in row["failing"] + row.get("goals", []):
        base = name.split("clause-")[-1]
        (rules.update(labels[base]) if base in labels else untagged.add(base))
    for path, line in re.findall(r"--> tests/programs/%s/([\w/.]+):(\d+)" % lib, text):
        owner = [entry for entry in spans.get(path, []) if entry[0] <= int(line)]
        if owner and (owner[-1][2] or labels.get(owner[-1][1])):
            rules |= owner[-1][2] | labels.get(owner[-1][1], set())
        elif owner:
            untagged.add(owner[-1][1])
    return rules, untagged

def main():
    rows = [json.loads(line) for line in open("bite.jsonl")]
    order, table = [], collections.defaultdict(dict)
    index = collections.Counter()
    for row in rows:
        if "rule" not in row:
            continue
        lib = row["lib"]; number = index[lib]; index[lib] += 1
        key = (row["rule"], row["wrong"])
        if key not in order:
            order.append(key)
        if row["build"] == 0:
            verdict = "**accepted**"
        else:
            labels, spans = read(lib)
            rules, untagged = hits(lib, labels, spans, row, open(f"bite/{lib}-{number:02d}.txt").read())
            others = sorted(rules - {row["rule"]}, key=lambda r: int(r[1:]))
            verdict = ("own rule" if row["rule"] in rules else "other rule (" + ", ".join(others) + ")" if others
                       else "untagged (" + ", ".join(sorted(untagged)[:2]) + ")")
        table[key][lib] = verdict
    print("| Rule | Wrong machine | Hand-written | vbt1 | vbt2 | vbt3 |\n|---|---|---|---|---|---|")
    for key in order:
        print(f"| {key[0]} | {key[1]} | " + " | ".join(table[key].get(lib, "") for lib in LIBS) + " |")
    print()
    for lib in LIBS:
        count = collections.Counter(re.sub(r" \(.*", "", table[key][lib]) for key in order)
        print(lib, dict(count))

main()
