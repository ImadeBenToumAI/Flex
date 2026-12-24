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
    for name in names:
        signal.alarm(5)
        try:
            with contextlib.redirect_stdout(io.StringIO()):
                space[name]()
            out[label + name] = ""
        except BaseException as error:
            at = [frame.lineno for frame in traceback.extract_tb(error.__traceback__) if frame.filename == "<checks>"]
            where = source.splitlines()[at[-1] - 1].strip() if at else ""
            out[label + name] = (where + " | " + repr(error))[:300]
        finally:
            signal.alarm(0)
print("VERDICTS" + json.dumps(out))
"""


def source(name):
    return (FIXTURE / "checks" / name).read_text()


def names(text):
    return tuple(re.findall(r"^def (r[0-9]+\w*)\(", text, re.M))


def run(files, sets, timeout=90):
    """Run test sets in one container: {label+name: "" when it passes, else why it fails}."""
    code = "SETS = " + repr(sets) + RUNNER
    with Container(files) as container:
        try:
            done = container.exec(["python", "-c", code], timeout=timeout)
        except subprocess.TimeoutExpired:
            done = None
    found = re.findall(r"^VERDICTS(.*)$", done.stdout.decode(errors="replace"), re.M) if done else []
    if not found:
        return {label + name: "did not run" for label, _, group in sets for name in group}
    return json.loads(found[-1])


def starter():
    return {path.relative_to(FIXTURE / "repo").as_posix(): path.read_bytes()
            for path in sorted((FIXTURE / "repo").rglob("*")) if path.is_file()}


def workload(task, arm):
    if task not in TASKS or arm not in "AC":
        raise ValueError(f"Unknown product workload {task} / {arm}")
    code = (FIXTURE / "C.dl").read_text()
    text = code if arm == "C" else (FIXTURE / "A.txt").read_text()
    return text, parse(code), starter(), CHECKS if arm == "C" else (), hidden


def core_workload(task, arm):
    text, program, files, checks, judge = workload(task, arm)
    bot = files["bot.py"].decode()
    if "import nlu\n" not in bot:
        raise ValueError("starter changed")
    files = {**files, "bot.py": bot.replace("import nlu\n", "import nlu\n" + CORE_LINE, 1).encode(),
             "README.md": files["README.md"] + CORE_README.encode(),
             "voicecore.py": (CORE / "voicecore.py").read_bytes(),
             "voicecore.bin": (CORE / "voicecore.bin").read_bytes()}
    return text, program, files, checks, judge


def gate(task, check, files):
    """The Flex proofs: one group of scripted calls."""
    if task not in TASKS or check not in CHECKS:
        raise ValueError(f"Unknown product proof {task} / {check}")
    return not any(run(files, (("", source("scenarios.py"), GROUPS[check]),), 30).values())


def explain(task, check, files):
    """Which scripted calls of the group fail, and the line that failed. Fixed text, no model."""
    failed = {name: why for name, why in run(files, (("", source("scenarios.py"), GROUPS[check]),), 30).items() if why}
    return "\n".join(f"Scripted call {name} fails: {why}" for name, why in failed.items())


def hidden(task, files, trace, repeat):
    own = source("scenarios.py")
    sets = [("own:", own, names(own))]
    if (FIXTURE / "checks" / "independent.py").exists():
        other = source("independent.py")
        sets.append(("ind:", other, names(other)))
    verdicts = run(files, tuple(sets))
    return {name: not why for name, why in verdicts.items()}, {}
