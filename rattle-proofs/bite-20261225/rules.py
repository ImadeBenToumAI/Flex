"""One line per rule R1-R15 from the bite test and its control.   python3 rules.py > RULES.md"""
import collections, json
LIBS = ("voicecore", "vbt1", "vbt2", "vbt3")
FLEX = {"R1": "ending", "R2": "inputs, bounds", "R3": "inputs, bounds", "R4": "ending, held", "R5": "pay, held", "R6": "pay, understood",
        "R7": "pay", "R8": "pay, held", "R9": "pay, understood", "R10": "ending", "R11": "ending, turns", "R12": "ending",
        "R13": "ending, turns", "R14": "privacy, log, bounds", "R15": "held"}
broken = collections.defaultdict(set)   # library -> functions whose identity wrapper alone breaks the build
for line in open("ident.jsonl"):
    row = json.loads(line)
    if row.get("build"):
        broken[row["lib"]] |= set(row["in_spec_table"])
index, cell = collections.Counter(), collections.defaultdict(lambda: collections.defaultdict(list))
for line in open("bite.jsonl"):
    row = json.loads(line)
    if "rule" not in row:
        continue
    lib = row["lib"]; number = index[lib]; index[lib] += 1
    text = open(f"bite/{lib}-{number:02d}.txt").read()
    if row["build"] == 0:
        verdict = "accepted"
    elif not row["in_spec_table"] and set(row["failing"]) <= {"validaccount", "validamount"} and row["failing"]:
        verdict = "rejected"           # no table to change: the rule is stated directly on the function
    elif not row["in_spec_table"]:
        verdict = "code only"          # the wrong machine could not be placed in the specification's table
    elif "The hypotheses hold, and the goal fails" in text:
        verdict = "counterexample"
    elif set(row["in_spec_table"]) & broken[lib]:
        verdict = "unknown"            # the control fails: the proof script breaks on the wrapper alone
    else:
        verdict = "rejected"
    cell[row["rule"]][lib].append(verdict)
def show(verdicts):
    if not verdicts:
        return "not tested"
    count = collections.Counter(verdicts)
    if count["accepted"]:
        return f"**hole** ({count['accepted']} of {len(verdicts)} accepted)"
    if count["counterexample"] + count["rejected"] == len(verdicts):
        return f"bites ({len(verdicts)} of {len(verdicts)}" + (", counterexample shown" if count["counterexample"] else "") + ")"
    return "unknown (" + ", ".join(f"{n} {k}" for k, n in count.items()) + ")"
print("| Rule | Hand-written | vbt1 | vbt2 | vbt3 | Flex gate checks (level new2) |\n|---|---|---|---|---|---|")
for n in range(1, 16):
    rule = f"R{n}"
    cells = ["no statement" if rule == "R14" else show(cell[rule][lib]) for lib in LIBS]
    print(f"| {rule} | " + " | ".join(cells) + f" | {FLEX[rule]} |")
print("\ncontrol (identity wrapper) fails on:", {k: sorted(v) for k, v in broken.items()})
