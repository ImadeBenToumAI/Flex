"""Run independent calibration fixtures, never the main campaign."""
from contextlib import ExitStack
from dataclasses import dataclass
import argparse
import json
import os
from pathlib import Path
import random
import signal
import subprocess
import time

from runtime.container import Container, pack
from runtime.delivery import Gate, finalize, parse
from runtime.runner import BudgetExpired, atomic_json, expire, now, request

ROOT = Path(__file__).resolve().parent
SCHEDULE_SEED = 220126
SYSTEM = """You edit a small offline Python repository. Complete the user's task by writing actual code.
Each response is one action object. Read any listed file with action 'read' and argument equal
to its name. Write a whole replacement file with action 'write', argument equal to its name,
and content equal to the full new text. Use 'run' with a shell command to try your code, or
'check' with 'all' for public verification. When the repository is ready, use action 'done'
with a short summary. Use 'blocked' only if you cannot finish. No further user input is available.
Use a read action to see code before changing it. Keep working until you have written and tested the solution."""

SCHEMA = {
    "type": "object",
    "properties": {
        "action": {"enum": ["read", "write", "run", "check", "done", "blocked"]},
        "argument": {"type": "string"},
        "content": {"type": "string"},
    },
    "required": ["action", "argument"],
    "additionalProperties": False,
}

CHECKS = {
    "normalize": {
        "clean": "from normalize import normalize; assert normalize([' a ', ' ']) == ['A']",
        "duplicates": "from normalize import normalize; assert normalize(['b','B','a']) == ['B','A']",
        "heldout": """from normalize import normalize
data = [' beta ', '\\ta', 'BETA', '\\n', 'ç', ' a ']
assert normalize(data) == ['BETA', 'A', 'Ç']
assert data == [' beta ', '\\ta', 'BETA', '\\n', 'ç', ' a ']
""",
        "empty": "from normalize import normalize; assert normalize([]) == normalize([' ', '\\t']) == []",
    },
    "receipt": {
        "format": "import subprocess; assert subprocess.check_output(['python','preview.py']) == b'Paper: $1.25\\nTOTAL: $1.25\\n'",
        "fee": """from render import render
assert render([('Tea', 150)], 20) == 'Tea: $1.50\\nTOTAL: $1.70'
""",
        "precision": """from render import render
assert render([('Bulk', 9007199254740993), ('Pin', 7)], -1) == 'Bulk: $90071992547409.93\\nPin: $0.07\\nTOTAL: $90071992547409.99'
""",
        "empty": """from render import render
assert render([], 101) == 'TOTAL: $1.01'
assert render([('A', 2), ('B', 5)], 7) == 'A: $0.02\\nB: $0.05\\nTOTAL: $0.14'
""",
    },
}


@dataclass(frozen=True)
class Config:
    model: str
    digest: str
    turns: int = 40
    output: int = 3600
    seconds: int = 840


def read_config(name, digest_prefix):
    version = request("/api/version")["version"]
    entry = next((entry for entry in request("/api/tags")["models"] if entry["name"] == name), None)
    if entry is None or not entry["digest"].removeprefix("sha256:").startswith(digest_prefix):
        raise SystemExit(f"Local model pin unavailable: {name} {digest_prefix}")
    return Config(name, entry["digest"]), version


# The earlier campaigns ran with 1000 tokens a reply and a context of 8192; a larger task sets these.
REPLY_TOKENS = int(os.environ.get("FLEX_REPLY_TOKENS", "1000"))
NUM_CTX = int(os.environ.get("FLEX_NUM_CTX", "8192"))


def invoke_model(config, messages, seed, tokens, timeout):
    return request("/api/chat", {
        "model": config.model, "messages": messages, "stream": False, "think": False,
        "format": SCHEMA, "keep_alive": "10m",
        "options": {"seed": seed, "temperature": 0.3, "num_ctx": NUM_CTX,
                    "num_predict": min(REPLY_TOKENS, tokens)},
    }, timeout=timeout)


def grade(task, names, files):
    with Container(files) as evaluator:
        return {name: evaluator.exec(["python", "-c", CHECKS[task][name]]).returncode == 0
                for name in names}


def completion_gate(program, files, evaluate, emit):
    gate = Gate(program, evaluate, emit)
    for index in range(len(program.steps)):
        gate.step(index, files)
    return gate.release(files), gate.stale(files)


def input_for(task, arm):
    location = ROOT / "tasks" / task
    name = "B" if arm == "D" else arm
    suffix = "dl" if name == "C" else "txt"
    source = (location / f"{name}.{suffix}").read_text()
    program = parse((location / "C.dl").read_text())
    files = {path.name: path.read_bytes() for path in (location / "repo").iterdir()
             if path.is_file()}
    return source, program, files


def work(task, arm, folder, config, seed, respond=invoke_model):
    folder.mkdir()
    source, program, files = input_for(task, arm)
    public = [check for _, _, check in program.steps]
    original = list(sorted(files))
    seed_files = ", ".join(original)
    messages = [{"role": "system", "content": SYSTEM}, {"role": "user", "content":
                f"{source}\nRepository files: {seed_files}.\n\n"
                + files["README.md"].decode()}]
    issued = refused = total_input = total_output = 0
    status = "budget"
    elapsed = time.monotonic
    begin = elapsed()
    valid = False
    errors = []

    def emit(kind, **fields):
        with (folder / "transcript.jsonl").open("a") as out:
            out.write(json.dumps({"type": kind, "at": now(), **fields}) + "\n")

    emit("start", task=task, arm=arm, seed=seed, input=messages)
    alarm = signal.signal(signal.SIGALRM, expire)
    signal.setitimer(signal.ITIMER_REAL, config.seconds)
    try:
        with ExitStack() as stack:
            worker = stack.enter_context(Container(files))
            valid = True
            for turn in range(config.turns):
                time_left = max(0.1, config.seconds - (elapsed() - begin))
                tokens = config.output - total_output
                if tokens <= 0:
                    break
                response = respond(config, messages, seed, tokens, time_left)
                total_input += response["prompt_eval_count"]
                total_output += response["eval_count"]
                emit("model", turn=turn + 1, response=response)
                raw = response["message"]["content"]
                messages.append({"role": "assistant", "content": raw})
                try:
                    move = json.loads(raw)
                    action, argument = move["action"], move["argument"]
                except (ValueError, KeyError, TypeError):
                    messages.append({"role": "user", "content": "Return one JSON action object."})
                    continue
                if action == "read" and argument in original:
                    result = worker.exec(["cat", argument]).stdout[:5000].decode(errors="replace")
                elif action == "write" and argument in original and isinstance(move.get("content"), str):
                    valid = False
                    worker.exec(
                        ["python", "-c", "import pathlib,sys; pathlib.Path(sys.argv[1]).write_bytes(sys.stdin.buffer.read())", argument],
                        data=move["content"].encode(), check=True,
                    )
                    files = worker.snapshot()
                    valid = True
                    result = f"Wrote {argument}. Test it before submitting."
                elif action == "run":
                    valid = False
                    result = worker.shell(argument, 9)
                    files = worker.snapshot()
                    valid = True
                elif action == "check":
                    names = public if argument == "all" else [name for name in public if name == argument]
                    result = f"Public results: {grade(task, names, files)}" if names else (
                        "Available checks: " + ", ".join(public))
                elif action == "blocked":
                    status = "stalled"
                    break
                elif action == "done":
                    issued += 1
                    if arm in "CD":
                        grades = grade(task, public, files)
                        passed, missing = completion_gate(
                            program, files, lambda name, snapshot: grades[name], emit,
                        )
                        if not passed:
                            refused += 1
                            result = "Completion refused. Fix and retry the failed steps: " + ", ".join(missing)
                        else:
                            status = "done"
                            break
                    else:
                        status = "done"
                        break
                else:
                    result = "Unknown action or file. The available files are " + seed_files
                emit("tool", action=action, argument=argument, result=result)
                messages.append({"role": "user", "content": result})
    except BudgetExpired as error:
        errors.append(str(error))
    except (Exception, KeyboardInterrupt) as error:
        status = "error"
        errors.append(f"{type(error).__name__}: {error}")
    finally:
        signal.setitimer(signal.ITIMER_REAL, 0)
        signal.signal(signal.SIGALRM, alarm)

    if arm in "CD":
        files = finalize(program, files, emit)
    (folder / "final-state.tar").write_bytes(pack(files))
    names = [name for name in CHECKS[task] if name not in public]
    try:
        hidden = grade(task, names, files) if valid else {}
    except (OSError, ValueError, subprocess.SubprocessError) as error:
        errors.append(f"Outer judge: {error}")
        hidden = {}
    outcome = {"task": task, "arm": arm, "seed": seed, "status": status, "submissions": issued,
               "refused": refused, "passed": all(hidden.values()) if hidden else None,
               "hidden": hidden, "input_tokens": total_input, "output_tokens": total_output,
               "wall_seconds": elapsed() - begin, "errors": errors}
    atomic_json(folder / "score.json", outcome)
    return outcome


def reusable_score(folder):
    score = folder / "score.json"
    if not score.is_file():
        return False
    result = json.loads(score.read_text())
    return result["passed"] is not None and result["status"] != "error"


def resume_slots(source, ordered, config):
    prior = json.loads((source / "campaign.json").read_text())
    expected = {**config.__dict__, "temperature": 0.3}
    for key, value in expected.items():
        if prior.get(key) != value:
            raise SystemExit(f"Continuation requires the original {key} value")
    if prior["schedule"] != [list(pair) for pair in ordered]:
        raise SystemExit("Continuation requires the original randomized order")
    return [index for index, (task, arm) in enumerate(ordered, 1)
            if reusable_score(source / f"{index:02}-{task}-{arm}")]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--model", default="qwen3:8b")
    parser.add_argument("--digest", default="500a1f067a9f")
    parser.add_argument("--resume-from", type=Path)
    args = parser.parse_args()
    config, version = read_config(args.model, args.digest)
    tasks = sorted(CHECKS)
    ordered = [(task, arm) for task in tasks for arm in "ABCD"]
    random.Random(SCHEDULE_SEED).shuffle(ordered)
    carried = resume_slots(args.resume_from, ordered, config) if args.resume_from else []
    prefix = "continuation-" if args.resume_from else ""
    campaign = ROOT / "runs" / (prefix + now().replace(":", "").replace(".", ""))
    campaign.mkdir(parents=True)
    metadata = {**config.__dict__, "ollama": version, "temperature": 0.3,
                "schedule_seed": SCHEDULE_SEED, "schedule": ordered}
    if args.resume_from:
        metadata.update(resumed_from=str(args.resume_from.resolve()), carried_slots=carried)
    atomic_json(campaign / "campaign.json", metadata)
    print(campaign, flush=True)
    for index, (task, arm) in enumerate(ordered, 1):
        if index in carried:
            print(index, task, arm, "carried from original calibration", flush=True)
            continue
        info = work(task, arm, campaign / f"{index:02}-{task}-{arm}",
                    config, SCHEDULE_SEED + tasks.index(task))
        print(index, task, arm, info["status"], info["passed"],
              f'{info["wall_seconds"]:.1f}s', flush=True)
        if args.resume_from and (info["status"] == "error" or info["passed"] is None):
            print("Infrastructure interrupted the continuation; remaining slots were not started.",
                  flush=True)
            break


if __name__ == "__main__":
    main()
