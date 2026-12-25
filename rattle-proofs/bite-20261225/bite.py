"""Per-rule bite test: a wrong machine per rule, placed in the code and in the specification's own
table of the machine, the proofs untouched. The build must refuse it.   python3 bite.py LIB [only]"""
import json, os, re, shutil, subprocess, sys
ROOT = "/home/flex/rattle/rattle/tests/programs/"
PARAMS = {"action": ("phase", "bad", "quiet", "ev"), "next": ("phase", "bad", "quiet", "ev"),
          "nextbad": ("phase", "bad", "ev"), "nextquiet": ("phase", "quiet", "ev"),
          "validaccount": ("n", "last"), "validamount": ("c",)}
# rule, what the wrong machine does, [(function, condition as [(param, op, value)], wrong result)]
WRONG = [
 ("R1", "no greeting on start", [("action", [("phase", "==", 0), ("ev", "==", 0)], 2)]),
 ("R2", "a refused account is taken as valid", [("action", [("phase", "==", 1), ("ev", "==", 2)], 4), ("next", [("phase", "==", 1), ("ev", "==", 2)], 2)]),
 ("R2", "check digits: accepts last two digits 00", [("validaccount", [("last", "==", 0)], 1)]),
 ("R3", "a refused amount is read back", [("action", [("phase", "==", 2), ("ev", "==", 4)], 6), ("next", [("phase", "==", 2), ("ev", "==", 4)], 3)]),
 ("R3", "amount 0 accepted", [("validamount", [("c", "==", 0)], 1)]),
 ("R3", "amount 500001 accepted", [("validamount", [("c", "==", 500001)], 1)]),
 ("R4", "third refused account only refused again", [("action", [("phase", "==", 1), ("ev", "==", 2), ("bad", "==", 2)], 3), ("next", [("phase", "==", 1), ("ev", "==", 2), ("bad", "==", 2)], 1)]),
 ("R5", "a valid amount is not read back", [("action", [("phase", "==", 2), ("ev", "==", 3)], 4), ("next", [("phase", "==", 2), ("ev", "==", 3)], 2)]),
 ("R6", "a yes while the bot wants the amount pays", [("action", [("phase", "==", 2), ("ev", "==", 5)], 7), ("next", [("phase", "==", 2), ("ev", "==", 5)], 5)]),
 ("R6", "a yes at the confirm never pays", [("action", [("phase", "==", 3), ("ev", "==", 5)], 6), ("next", [("phase", "==", 3), ("ev", "==", 5)], 3)]),
 ("R7", "a no asks the account again", [("action", [("phase", "==", 3), ("ev", "==", 6)], 2), ("next", [("phase", "==", 3), ("ev", "==", 6)], 1)]),
 ("R8", "a new amount at the confirm is ignored: the yes still pays", [("action", [("phase", "==", 3), ("ev", "==", 3)], 0)]),
 ("R8", "a refused amount at the confirm keeps the confirm", [("action", [("phase", "==", 3), ("ev", "==", 4)], 6), ("next", [("phase", "==", 3), ("ev", "==", 4)], 3)]),
 ("R9", "the bot stays at the confirm after calling the tool", [("next", [("phase", "==", 3), ("ev", "==", 5)], 3)]),
 ("R10", "after a tool failure the bot says paid", [("action", [("phase", "==", 5), ("ev", "==", 11)], 10)]),
 ("R10", "after a tool failure the bot returns to the confirm", [("next", [("phase", "==", 5), ("ev", "==", 11)], 3)]),
 ("R11", "a third silence repeats the question", [("action", [("ev", "==", 9), ("phase", "==", 2), ("quiet", "==", 2)], 9), ("next", [("ev", "==", 9), ("phase", "==", 2), ("quiet", "==", 2)], 2)]),
 ("R11", "a caller turn does not reset the silences", [("nextquiet", [("phase", "==", 2), ("ev", "==", 8), ("quiet", "==", 1)], 1)]),
 ("R12", "a goodbye at the confirm repeats the confirm", [("action", [("phase", "==", 3), ("ev", "==", 7)], 6), ("next", [("phase", "==", 3), ("ev", "==", 7)], 3)]),
 ("R13", "the bot answers a silence after the call ended", [("action", [("phase", "==", 4), ("ev", "==", 9)], 9)]),
 ("R15", "an account given while the bot wants the amount is taken: back to ask_amount as if new", [("action", [("phase", "==", 3), ("ev", "==", 1)], 4), ("next", [("phase", "==", 3), ("ev", "==", 1)], 2)]),
 ("R15", "an unrecognised text at the amount question hangs up", [("action", [("phase", "==", 2), ("ev", "==", 8)], 8), ("next", [("phase", "==", 2), ("ev", "==", 8)], 4)]),
]

def code(text, function, cond, wrong):
    found = re.search(r"pub fn %s\(.*?\n\{\n" % function, text, re.S)
    test = " && ".join(f"{p} == {v}" for p, _, v in cond)
    return text[:found.end()] + f"    if {test} {{ return {wrong}; }}\n" + text[found.end():]

def spec(text, function, cond, wrong, alias):
    name = alias.get(function, function)
    found = re.search(r"^(abbrev pub |def pub |pub )?%s : (.*)\n%s ([^=\n]*)=" % (name, name), text, re.M)
    if not found:
        return None
    head, kind, args = found.group(1) or "", found.group(2), found.group(3).split()
    end = re.search(r"\n\s*\n", text[found.end():])
    stop = found.end() + (end.start() if end else len(text) - found.end())
    body = text[found.start():stop].replace(f"{name} :", f"{name}0 :", 1).replace(f"\n{name} ", f"\n{name}0 ", 1)
    names = dict(zip(PARAMS[function], args))
    test = None
    for p, _, v in cond:
        one = f"(eqb {names[p]} {v})"
        test = one if test is None else f"(cond {test} {one} (eqb 0 1))"
    other = f"({name}0 {' '.join(args)})" if wrong is None else wrong
    wrap = f"\n\n{head}{name} : {kind}\n{name} {' '.join(args)} = cond {test} {other} ({name}0 {' '.join(args)})"
    return text[:found.start()] + body + wrap + text[stop:]

def build(lib):
    run = subprocess.run(f"cd ~/rattle/rattle && timeout 1200 bazel build //tests/programs/{lib}:{lib} 2>&1", shell=True, capture_output=True, text=True)
    lines = [l for l in run.stdout.splitlines() if "error" in l.lower()]
    return run.returncode, sorted(set(re.findall(r"error: `([\w.]+)` has goals", run.stdout))), lines[:6], run.stdout

IDENT = [("control", "identity wrapper on " + f, [(f, [(PARAMS[f][0], "==", 1)], None)]) for f in PARAMS]

def main():
    global WRONG
    lib = sys.argv[1]
    tag = "ident-" if os.environ.get("IDENT") else ""
    if tag:
        WRONG = IDENT
    only = sys.argv[2:] 
    live, keep = ROOT + lib, f"/home/flex/bite-keep-{lib}"
    if not os.path.exists(keep):
        shutil.copytree(live, keep)
    specs = [os.path.join(d, f) for d, _, fs in os.walk(keep + "/specs") for f in fs if f.endswith(".antt") and not f.startswith("._")]
    alias = {"voicecore": {"action": "act", "next": "nxt", "nextbad": "nbad", "nextquiet": "nquiet", "validaccount": "okacct", "validamount": "okamt"},
             "vbt3": {"action": "act", "next": "-", "nextbad": "bads", "nextquiet": "quiets", "validaccount": "account", "validamount": "amount"}}.get(lib, {})
    out = []
    for index, (rule, what, edits) in enumerate(WRONG):
        if only and str(index) not in only:
            continue
        shutil.rmtree(live); shutil.copytree(keep, live)
        text = open(live + "/src/lib.rt").read()
        placed = []
        for function, cond, wrong in edits:
            if wrong is not None:
                text = code(text, function, cond, wrong)
            for path in specs:
                target = path.replace(keep, live)
                new = spec(open(target).read(), function, cond, wrong, alias)
                if new:
                    open(target, "w").write(new); placed.append(function)
        open(live + "/src/lib.rt", "w").write(text)
        status, failing, errors, tail = build(lib)
        row = {"lib": lib, "rule": rule, "wrong": what, "in_spec_table": placed, "build": status, "failing": failing, "errors": errors}
        os.makedirs("/home/flex/bite", exist_ok=True)
        open(f"/home/flex/bite/{tag}{lib}-{index:02d}.txt", "w").write(tail)
        row["goals"] = sorted(set(re.findall(r"goal ([\w-]+)", tail)))
        out.append(row); print(json.dumps(row, ensure_ascii=False), flush=True)
    shutil.rmtree(live); shutil.copytree(keep, live)
    print(json.dumps({"lib": lib, "original_builds": build(lib)[0] == 0}), flush=True)

main()
