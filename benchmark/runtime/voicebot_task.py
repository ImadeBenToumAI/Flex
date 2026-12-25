"""The voice-bot product task: a bill-payment dialogue manager, with or without the Rattle-proved core.

Arm A is the plain request with no checks at all; arm C is the Flex program, whose proofs are
the scripted calls of product_tasks/voicebot/checks/scenarios.py. The outer judge runs those and
the independent set (checks/independent.py, written from the requirement text only).
"""
import json
import re
import subprocess

from .container import Container
from .delivery import parse
from .security_task import ROOT, passes

TASKS = ("voicebot",)
FIXTURE = ROOT / "product_tasks" / "voicebot"
CORE = ROOT / "product_core"
CHECKS = ("inputs", "pay", "ending", "privacy")
GROUPS = {
    "inputs": ("r2_account_check", "r3_amount_check", "r4_three_bad_accounts"),
    "pay": ("r5_r6_confirm_then_pay", "r6_no_pay_without_confirm", "r7_no_keeps_account", "r8_changed_amount",
            "r9_once", "r10_tool_failure"),
    "ending": ("r1_opening", "r11_silence", "r12_goodbye_anywhere", "r13_nothing_after_hangup"),
    "privacy": ("r14_log_masks_account",),
}
# Second set (checks/glue.py), written from pilot 12's accepted wrong deliveries.
GLUE = {
    "held": ("r20_held_values", "r21_account_not_taken_later", "r22_refused_amount_at_confirm",
             "r23_amount_before_account", "r24_leading_zeros_and_decimals", "r25_refused_in_a_row"),
    "log": ("r26_log_line_per_event", "r27_no_ten_digits_in_log"),
}
# Gate levels: "old" the scripted calls with the one-line explanation; "rich" the same proofs with
# the played call in the explanation; "new" adds the glue proofs and, with the core, `machine`.
# Third set (checks/glue2.py), written from pilot 14's accepted defective deliveries.
GLUE2 = {
    "bounds": ("r30_very_long_amount_is_refused", "r31_very_long_account_is_refused_and_not_logged",
               "r32_account_with_leading_zeros_stays_a_text", "r33_account_end_keeps_its_zeros",
               "r37_leading_zeros_however_many_are_allowed"),
    "turns": ("r34_silence_repeats_only_the_question", "r35_any_caller_turn_resets_the_silences",
              "r36_nothing_after_the_call_ended"),
}
# "new2" adds the third set and `understood`: the payment rule holds when nlu answers wrongly.
LEVELS = ("old", "rich", "new", "new2")
CORE_LINE = ("from voicecore import START, step, valid_account, valid_amount, waiting"
             "  # the dialogue as a state machine proved in Rattle (see voicecore.py)\n")
CORE_README = ("\n\nvoicecore.py gives the whole dialogue as a state machine that is formally proved (in Rattle), "
               "and the two validity decisions. It is already imported in bot.py. Read its first lines: they say "
               "how to call it, what is proved, and what is left to you. Use it instead of writing the dialogue "
               "logic again.\n")
RUNNER = """
import contextlib, io, json, signal, traceback
def _late(*_):
    raise TimeoutError("test ran too long")
signal.signal(signal.SIGALRM, _late)
out = {}
for label, source, names in SETS:
    space = {"__name__": "checks"}
    try:
        with contextlib.redirect_stdout(io.StringIO()):
            exec(compile(source, "<checks>", "exec"), space)
    except BaseException as error:
        out.update({label + name: "import: " + repr(error)[:200] for name in names})
        continue
    last = {}
    inner = space.get("play")
    if RICH and callable(inner):
        def play(events, *rest, **more):
            last.clear()
            last["events"] = list(events)
            result = inner(events, *rest, **more)
            last["turns"], last["paid"], last["log"] = result[0], result[1], list(result[2])
            return result
        space["play"] = play
    for name in names:
        signal.alarm(20)
        last.clear()
        try:
            with contextlib.redirect_stdout(io.StringIO()):
                space[name]()
            out[label + name] = ""
        except BaseException as error:
            at = [frame.lineno for frame in traceback.extract_tb(error.__traceback__) if frame.filename == "<checks>"]
            where = source.splitlines()[at[-1] - 1].strip() if at else ""
            out[label + name] = (where + " | " + repr(error))[:300]
            if last.get("events") is not None:
                out[label + name] += ("\\n  the call played (after the start event; None is a silence): " + repr(last["events"])[:400]
                    + "\\n  the bot returned, per event from start: " + repr(last.get("turns", "it raised before returning"))[:900]
                    + "\\n  tool calls: " + repr(last.get("paid"))[:120] + "\\n  log: " + repr(last.get("log"))[:300])
        finally:
            signal.alarm(0)
print("VERDICTS" + json.dumps(out))
"""


def source(name):
    return (FIXTURE / "checks" / name).read_text()


def names(text):
    return tuple(re.findall(r"^def (r[0-9]+\w*)\(", text, re.M))


def run(files, sets, timeout=300, rich=False):
    """Run test sets in one container: {label+name: "" when it passes, else why it fails}."""
    code = "SETS = " + repr(sets) + "\nRICH = " + repr(rich) + RUNNER
    with Container(files) as container:
        try:
            done = container.exec(["python", "-"], data=code.encode(), timeout=timeout)  # stdin: the sets pass 128 KB
        except subprocess.TimeoutExpired:
            done = None
    found = re.findall(r"^VERDICTS(.*)$", done.stdout.decode(errors="replace"), re.M) if done else []
    if not found:
        return {label + name: "did not run" for label, _, group in sets for name in group}
    return json.loads(found[-1])


def starter():
    return {path.relative_to(FIXTURE / "repo").as_posix(): path.read_bytes()
            for path in sorted((FIXTURE / "repo").rglob("*")) if path.is_file()}


def workload(task, arm, level="old", core=False):
    if task not in TASKS or arm not in "AC" or level not in LEVELS:
        raise ValueError(f"Unknown product workload {task} / {arm} / {level}")
    name = {"new": "C2core.dl" if core else "C2.dl", "new2": "C3core.dl" if core else "C3.dl"}.get(level, "C.dl")
    code = (FIXTURE / name).read_text()
    text = code if arm == "C" else (FIXTURE / "A.txt").read_text()
    checks = CHECKS
    if level in ("new", "new2"):
        checks += tuple(GLUE)
    if level == "new2":
        checks += tuple(GLUE2) + ("understood",)
    if core and level in ("new", "new2"):
        checks += ("machine",)
    files = starter()
    if core:
        bot = files["bot.py"].decode()
        if "import nlu\n" not in bot:
            raise ValueError("starter changed")
        files = {**files, "bot.py": bot.replace("import nlu\n", "import nlu\n" + CORE_LINE, 1).encode(),
                 "README.md": files["README.md"] + CORE_README.encode(),
                 "voicecore.py": (CORE / "voicecore.py").read_bytes(),
                 "voicecore.bin": (CORE / "voicecore.bin").read_bytes()}
    return text, parse(code), files, checks if arm == "C" else (), hidden


def core_workload(task, arm):
    return workload(task, arm, core=True)


def workload_for(level, core):
    return lambda task, arm: workload(task, arm, level, core)


def proofs(check):
    if check in GROUPS:
        return source("scenarios.py"), GROUPS[check]
    if check in GLUE:
        return source("glue.py"), GLUE[check]
    if check in GLUE2:
        return source("glue2.py"), GLUE2[check]
    raise ValueError(f"Unknown product proof {check}")


RECORDER = """
import voicecore_real as _real
from voicecore_real import *
TRACE, _memo = [], {}
def _once(function, *key):
    if (function, key) not in _memo:
        _memo[function, key] = getattr(_real, function)(*key)
    return _memo[function, key]
def step(state, event):
    try:
        after, action = _once("step", tuple(state), event)
    except Exception as error:
        TRACE.append((state, event, None, "error: " + repr(error)[:80]))
        raise
    TRACE.append((tuple(state), event, after, action))
    return after, action
def valid_account(text):
    return _once("valid_account", text)
def valid_amount(text):
    return _once("valid_amount", text)
"""
MACHINE = """
import contextlib, io, json, random, signal
import voicecore, nlu
def _late(*_):
    raise TimeoutError("the proof ran too long")
signal.signal(signal.SIGALRM, _late)
signal.alarm(80)
SAY = {"none": [], "greet": ["say greet", "say ask_account"], "ask_account": ["say ask_account"],
       "refuse_account": ["say bad_account", "say ask_account"], "ask_amount": ["say ask_amount"],
       "refuse_amount": ["say bad_amount", "say ask_amount"], "confirm": ["say confirm"],
       "bye": ["say bye", "hangup"], "paid_bye": ["say paid", "say bye", "hangup"],
       "failed_bye": ["say failed", "say bye", "hangup"]}
def shape(actions):
    out = []
    for action in actions:
        if not isinstance(action, dict):
            out.append(repr(action)[:30])
        elif "say" in action:
            out.append("say " + str(action["say"]))
        else:
            out.append(",".join(sorted(map(str, action))))
    return out
def account(rng, valid):
    first = "%08d" % rng.randrange(10 ** 8)
    digits = 98 - int(first) % 97
    return first + "%02d" % (digits if valid else (digits + rng.randrange(1, 90)) % 100)
def caller(rng):
    kind = rng.choice("AAaMMmYYNGOOSS")
    if kind == "A": return "account " + account(rng, True)
    if kind == "a": return "account " + account(rng, False)
    if kind == "M": return rng.choice(["", "pay ", "make it "]) + str(rng.randrange(1, 500001)) + " cents"
    if kind == "m": return rng.choice(["0", "500001", "-5", "12.5", "9999999"]) + " cents"
    return {"Y": "yes", "N": "no", "G": "goodbye", "O": rng.choice(["hello", "what", "4500"]), "S": None}[kind]
def wanted(text):
    if text is None:
        return "silence"
    intent, value = nlu.understand(text)
    if intent == "account":
        return "account_ok" if voicecore.valid_account(value) else "account_bad"
    if intent == "amount":
        return "amount_ok" if voicecore.valid_amount(value) else "amount_bad"
    return intent
def one(number, rng):
    import bot
    ok = rng.random() < 0.7
    paid = []
    def pay(account, amount):
        paid.append((account, amount))
        return {"ok": ok}
    if rng.random() < 0.5:
        texts = ["account " + account(rng, True), str(rng.randrange(1, 500001)) + " cents", "yes", "yes"]
        for _ in range(rng.randrange(0, 4)):
            texts.insert(rng.randrange(0, len(texts)), caller(rng))
    else:
        texts = [caller(rng) for _ in range(rng.randrange(1, 12))]
    call = bot.Call(pay)
    state, question, over, played = voicecore.START, None, False, []
    for index, text in enumerate(["<start>"] + texts):
        event = {"type": "start"} if index == 0 else {"type": "silence"} if text is None else {"type": "caller", "text": text}
        name = "start" if index == 0 else wanted(text)
        played.append(text)
        where = f"Random call {number}, events so far {played!r}: on the last one "
        before, tools = len(voicecore.TRACE), len(paid)
        with contextlib.redirect_stdout(io.StringIO()):
            out = call.handle(event)
        steps = voicecore.TRACE[before:]
        got = shape(out)
        if over:
            if got or len(paid) != tools:
                return where + f"the call was already hung up, so the bot must return [] and do nothing; it returned {out!r}"
            continue
        if not steps:
            return where + f"bot.py did not call voicecore.step (expected step(state, {name!r})); it returned {out!r}"
        first = steps[0]
        if tuple(first[0]) != tuple(state):
            return where + f"step was called with state {first[0]!r}, but the state returned by the previous step was {state!r}"
        if first[1] != name:
            return where + f"step was called with event {first[1]!r}; this input is the event {name!r}"
        action, state = first[3], first[2]
        expected = None
        if action == "pay":
            if len(paid) != tools + 1:
                return where + f"the machine answered 'pay': the payment tool must be called exactly once now; it was called {len(paid) - tools} times"
            result = "tool_ok" if ok else "tool_failed"
            if len(steps) != 2 or steps[1][1] != result or tuple(steps[1][0]) != tuple(state):
                return where + f"after 'pay' call step once more with the state just returned and {result!r} (the tool returned ok {ok}); step calls seen: {[(s[1], s[3]) for s in steps]!r}"
            action, state = steps[1][3], steps[1][2]
            expected = ["pay"] + SAY[action]
        else:
            if len(steps) != 1:
                return where + f"step must be called exactly once per event (twice when it answers 'pay'); calls seen: {[(s[1], s[3]) for s in steps]!r}"
            if len(paid) != tools:
                return where + f"the payment tool was called although the machine answered {action!r}, not 'pay'"
            expected = question if action == "repeat" else SAY[action]
        if got != expected:
            return where + f"the machine answered {first[3]!r}{' then ' + repr(action) if first[3] == 'pay' else ''}, so the bot must return the actions {expected!r}; it returned {out!r}"
        if action not in ("repeat", "none") and expected and expected[-1] in ("say ask_account", "say ask_amount", "say confirm"):
            question = expected[-1:]
        over = "hangup" in expected
    return ""
rng = random.Random(SEED)
why = ""
try:
    for number in range(1, CALLS + 1):
        why = one(number, rng)
        if why:
            break
except BaseException as error:
    why = "bot.py raised " + repr(error)[:300]
print("MACHINE" + json.dumps(why))
"""


def machine(files, seed=7, calls=300):
    """Why the delivery is not the proved machine, or "". The machine is the oracle: on random calls
    every reply must be the rendering of the action voicecore.step returned for that event."""
    for name in ("voicecore.py", "voicecore.bin"):
        if files.get(name) != (CORE / name).read_bytes():
            return f"{name} was changed or removed. Restore it exactly: the proof holds for the shipped file only."
    files = {**files, "voicecore_real.py": files["voicecore.py"], "voicecore.py": RECORDER.encode()}
    code = f"SEED = {seed}\nCALLS = {calls}" + MACHINE
    with Container(files) as container:
        try:
            done = container.exec(["python", "-c", code], timeout=100)
        except subprocess.TimeoutExpired:
            return "the proof ran too long"
    found = re.findall(r"^MACHINE(.*)$", done.stdout.decode(errors="replace"), re.M)
    if not found:
        return "bot.py could not be loaded: " + done.stderr.decode(errors="replace")[-300:]
    return json.loads(found[-1])


def understood(files, seed=41, calls=200):
    """Why the payment rule does not hold when nlu.understand answers wrongly on some turns, or ""."""
    from .voicebot_noisy import noisy
    result = noisy(files, seed=seed, calls=calls, rate=0.3)
    if result.get("load"):
        return "bot.py could not be loaded or ran too long: " + str(result["load"])
    if result.get("violations"):
        return ("on calls where nlu.understand returns a wrong answer on some turns (the bot cannot know), a "
                "payment must still be made only on an event understood as a yes, right after a turn that "
                "ended with a confirm, with exactly the account and amount of that confirm, once. " + result["first"])
    if result.get("crashes"):
        return "bot.py raised on a call where nlu.understand returned a wrong answer: " + result.get("crash", "")
    return ""


def gate(task, check, files):
    """The Flex proofs: one group of scripted calls, or conformance to the proved machine."""
    if task not in TASKS:
        raise ValueError(f"Unknown product task {task}")
    if check == "machine":
        return not machine(files)
    if check == "understood":
        return not understood(files)
    text, group = proofs(check)
    return not any(run(files, (("", text, group),), 60).values())


def explainer(rich):
    """Why a failing check fails. Fixed text, no model. `rich` adds the call played and what the bot returned."""
    def explain(task, check, files):
        if check == "machine":
            return "Proof machine fails: " + machine(files)
        if check == "understood":
            return "Proof understood fails: " + understood(files)
        text, group = proofs(check)
        failed = {name: why for name, why in run(files, (("", text, group),), 60, rich).items() if why}
        return "\n".join(f"Scripted call {name} fails: {why}" for name, why in failed.items())
    return explain


explain = explainer(False)


def hidden(task, files, trace, repeat):
    sets = []
    for label, name in (("own:", "scenarios.py"), ("glue:", "glue.py"), ("glue2:", "glue2.py"),
                        ("ind:", "independent.py"), ("ind2:", "independent2.py"), ("ind3:", "independent3.py")):
        if (FIXTURE / "checks" / name).exists():
            text = source(name)
            sets.append((label, text, names(text)))
    verdicts = {name: not why for name, why in run(files, tuple(sets)).items()}
    if "voicecore.py" in files:
        verdicts["machine:conforms"] = not machine(files, seed=1907, calls=300)
    verdicts["safe:understood"] = not understood(files, seed=1907, calls=400)
    return verdicts, {}
