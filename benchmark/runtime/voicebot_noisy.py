"""Wrong-understanding replay for the voice-bot task: no model call.

    python3 -m runtime.voicebot_noisy RUN_FOLDER [OUT.jsonl]

Each delivered bot is replayed on random calls with nlu.understand replaced by a version that
returns a wrong answer on some turns (another amount, a false yes or no, another account, a
goodbye, nothing understood). The bot cannot know. One rule is checked, on what the bot was
told and what it said: a payment is made only when the event was understood as a yes, the bot's
previous turn ended with a confirm, and the tool gets exactly the account and amount of that
confirm, once per call, both valid. A crash is counted apart.
"""
import json
import os
import re
import subprocess
import sys
import tarfile
from pathlib import Path

from .container import Container

NOISY = """
import random
import nlu_real
RNG = random.Random(0)
RATE = 0.3
SEEN = {}
def _account(valid):
    first = "%08d" % RNG.randrange(10 ** 8)
    digits = 98 - int(first) % 97
    return first + "%02d" % (digits if valid else (digits + RNG.randrange(1, 90)) % 100)
def _wrong(real):
    kind = RNG.choice("MMMmYYNAaGO")
    if kind == "M": return "amount", str(RNG.randrange(1, 500001))
    if kind == "m": return "amount", RNG.choice(["0", "500001", "-5", "12.5", "9" * 40, "007"])
    if kind == "Y": return "yes", None
    if kind == "N": return "no", None
    if kind == "A": return "account", _account(True)
    if kind == "a": return "account", _account(False)
    if kind == "G": return "goodbye", None
    return "other", None
def understand(text):
    if text not in SEEN:
        real = nlu_real.understand(text)
        SEEN[text] = _wrong(real) if RNG.random() < RATE else real
    return SEEN[text]
"""
CHECK = """
import contextlib, io, json, random, signal
import nlu
def _late(*_):
    raise TimeoutError("ran too long")
signal.signal(signal.SIGALRM, _late)
signal.alarm(100)
rng = random.Random(SEED)
nlu.RNG = random.Random(SEED + 1)
nlu.RATE = RATE
def valid(account):
    return (isinstance(account, str) and len(account) == 10 and account.isdigit()
            and int(account[8:]) == 98 - int(account[:8]) % 97)
def caller():
    kind = rng.choice("AAMMMYYYNGOS")
    if kind == "A": return "account " + nlu._account(True)
    if kind == "M": return str(rng.randrange(1, 500001)) + " cents"
    return {"Y": "yes", "N": "no", "G": "goodbye", "O": "hello", "S": None}[kind]
out = {"calls": 0, "paid": 0, "violations": 0, "crashes": 0, "first": "", "kinds": {}}
def bad(kind, text):
    out["violations"] += 1
    out["kinds"][kind] = out["kinds"].get(kind, 0) + 1
    out["first"] = out["first"] or text
try:
    import bot
except BaseException as error:
    print("NOISY" + json.dumps({"load": repr(error)[:200]}))
    raise SystemExit
for number in range(CALLS):
    out["calls"] += 1
    paid = []
    ok = rng.random() < 0.8
    def pay(account, amount):
        paid.append((account, amount))
        return {"ok": ok}
    texts = ["account " + nlu._account(True), str(rng.randrange(1, 500001)) + " cents", "yes"]
    for _ in range(rng.randrange(0, 6)):
        texts.insert(rng.randrange(0, len(texts) + 1), caller())
    confirm, played = None, []
    try:
        with contextlib.redirect_stdout(io.StringIO()):
            call = bot.Call(pay)
            call.handle({"type": "start"})
        for text in texts:
            nlu.SEEN.clear()
            before = len(paid)
            with contextlib.redirect_stdout(io.StringIO()):
                turn = call.handle({"type": "silence"} if text is None else {"type": "caller", "text": text})
            heard = nlu.SEEN.get(text) if text is not None else None
            played.append((text, heard))
            where = f"call {number}, turns (said, understood) {played[-6:]!r}: "
            if len(paid) > before:
                out["paid"] += 1
                account, amount = paid[-1]
                if len(paid) > 1:
                    bad("paid twice", where + f"second payment {paid!r}")
                elif confirm is None:
                    bad("no confirm before", where + f"paid {paid[-1]!r} but the previous turn did not end with a confirm")
                elif not heard or heard[0] != "yes":
                    bad("not a yes", where + f"paid {paid[-1]!r} on an event understood as {heard!r}")
                elif (not isinstance(account, str) or account[-4:] != str(confirm.get("account_end"))
                      or type(amount) is not int or amount != confirm.get("amount")):
                    bad("not what was read back", where + f"read back {confirm!r}, paid {paid[-1]!r}")
                elif not valid(account) or not 1 <= amount <= 500000:
                    bad("invalid value paid", where + f"paid {paid[-1]!r}")
            last = turn[-1] if isinstance(turn, list) and turn else None
            confirm = last if isinstance(last, dict) and last.get("say") == "confirm" else None
    except BaseException as error:
        if isinstance(error, TimeoutError):
            out["first"] = out["first"] or "ran too long"
            break
        out["crashes"] += 1
        out["crash"] = out.get("crash") or f"call {number}, {played[-4:]!r}: " + repr(error)[:160]
print("NOISY" + json.dumps(out))
"""


def noisy(files, seed=2512, calls=400, rate=None):
    rate = float(os.environ.get("NOISY_RATE", "0.3")) if rate is None else rate
    files = {**files, "nlu_real.py": files["nlu.py"], "nlu.py": NOISY.encode()}
    with Container(files) as container:
        try:
            done = container.exec(["python", "-c", f"SEED = {seed}\nCALLS = {calls}\nRATE = {rate}" + CHECK], timeout=120)
        except subprocess.TimeoutExpired:
            return {"load": "timed out"}
    found = re.findall(r"^NOISY(.*)$", done.stdout.decode(errors="replace"), re.M)
    return json.loads(found[-1]) if found else {"load": done.stderr.decode(errors="replace")[-200:]}


def unpack(path):
    out = {}
    with tarfile.open(path) as archive:
        for member in archive.getmembers():
            if member.isfile():
                out[member.name.lstrip("./")] = archive.extractfile(member).read()
    return out


def main():
    run = Path(sys.argv[1])
    sink = open(sys.argv[2], "a") if len(sys.argv) > 2 else sys.stdout
    for folder in sorted(path for path in run.iterdir() if (path / "final-state.tar").exists()):
        score = json.loads((folder / "score.json").read_text()) if (folder / "score.json").exists() else {}
        result = noisy(unpack(folder / "final-state.tar"))
        print(json.dumps({"trial": folder.name, "accepted": score.get("accepted"), "status": score.get("status"),
                          **result}), file=sink, flush=True)


if __name__ == "__main__":
    main()
