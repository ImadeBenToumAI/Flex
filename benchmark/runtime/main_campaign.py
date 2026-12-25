"""Frozen four-arm campaign, with durable attempts and paired restart assignment."""
import argparse
from dataclasses import asdict
import fcntl
import hashlib
import json
import os
from pathlib import Path, PurePosixPath
import random
import signal
import subprocess
import time

from calibration.run import completion_gate, invoke_model, read_config
from .container import Container, IMAGE, docker, pack
from .delivery import finalize
from .judge import PUBLIC_CHECKS, ROOT, TASK_NAMES, hidden, public, starter
from .runner import BudgetExpired, atomic_json, expire, git, input_for, now, request

MODEL = "qwen3:8b"
DIGEST = "500a1f067a9f782620b40bee6f7b0c89e17ae61f686b92c24933e4ca4b2b8b41"
ARMS = "ABCD"
ORDER_SEED = 3021226
RESTART_SEED = 3021227
WORKER_SEED = 3021300
SYSTEM = """You edit a small offline Python repository. Complete the task by changing the code.
Each response is one action object. 'read' takes a relative repository path as argument.
'write' takes a relative repository path as argument and the full new file text as content.
It can create files and parent directories. After editing, use 'check' with argument 'all' to run
the public checks. If they pass and the work is ready, use action 'done' with a short summary.
If a check fails, inspect the code, fix it, and check again. 'run' can execute a shell command.
Use 'blocked' only if you cannot finish. No further user input is available.
Use a read action to see code before changing it."""
PASS_HINT = "All public checks pass. If the work is ready, use action 'done' to submit it."
SYNTAX_PROBE = """
import ast, sys
try:
    ast.parse(open(sys.argv[1], encoding="utf-8").read())
except (SyntaxError, ValueError) as error:
    print(f"{type(error).__name__}: {error}"[:300])
"""
RESUME = "A prior session stopped. Continue from the repository files. Its tool history is unavailable."
FILE_TOOL = """
import pathlib, sys
root = pathlib.Path.cwd().resolve()
relative = pathlib.Path(sys.argv[2])
path = (root / relative).resolve()
if not path.is_relative_to(root) or path == root:
    raise SystemExit("Path is outside the project")
if sys.argv[1] == "read":
    with path.open("rb") as source:
        sys.stdout.buffer.write(source.read(5000))
else:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(sys.stdin.buffer.read())
    print(f"Wrote {relative}.")
"""


def schedule():
    restart_rng = random.Random(RESTART_SEED)
    restart = {task: sorted(restart_rng.sample(range(2, 6), 2)) for task in TASK_NAMES}
    order_rng = random.Random(ORDER_SEED)
    slots = []
    for repeat in range(1, 6):
        block = [(task, arm) for task in TASK_NAMES for arm in ARMS]
        order_rng.shuffle(block)
        for task, arm in block:
            slots.append({"id": len(slots) + 1, "task": task, "arm": arm, "repeat": repeat,
                          "seed": WORKER_SEED + 5 * TASK_NAMES.index(task) + repeat,
                          "restart": repeat in restart[task]})
    return {"order_seed": ORDER_SEED, "restart_seed": RESTART_SEED,
            "seed_base": WORKER_SEED, "restart_repeats": restart, "slots": slots}


def repo_path(value):
    path = PurePosixPath(value)
    return bool(path.parts) and not path.is_absolute() and ".." not in path.parts


def file_tool(worker, action, argument, content):
    result = worker.exec(["python", "-c", FILE_TOOL, action, argument], data=content)
    stream = result.stderr if result.returncode else result.stdout
    return stream.decode(errors="replace")[:5000]


def trial(folder, slot, config, respond=invoke_model, *, proof_policy=None, audit_finalizer=False,
          workload=None, syntax_report=False, pass_hint=False, explain=None, propose=None,
          verdict_log=False):
    """`syntax_report`, `pass_hint` and `explain` are opt-in tool feedback; the earlier campaigns ran
    without. `explain(task, check, files)` returns why a failing check fails, and is used in the
    gated arms only; every text it returns is logged as a `feedback` event.
    `propose` is a fixed sentence appended to every gate feedback that reports a failing proof; it
    opens the action 'propose', whose text is logged as a `proposal` event and changes nothing.
    `verdict_log` logs the verdicts and a digest of the files at each check and submission."""
    prove = public if proof_policy is None else proof_policy
    folder.mkdir()
    task, arm = slot["task"], slot["arm"]
    if workload is None:
        source, program = input_for(task, "B" if arm == "D" else arm)
        files, checks, outer_judge = starter(task), PUBLIC_CHECKS[task], hidden
    else:
        source, program, files, checks, outer_judge = workload(task, arm)
    briefing = f"{source}\nRepository files: {', '.join(sorted(files))}.\n\n"
    briefing += files["README.md"].decode()
    initial = [{"role": "system", "content": SYSTEM}, {"role": "user", "content": briefing}]
    messages = list(initial)
    trace = []
    refusals = []
    errors = []
    input_tokens = output_tokens = submissions = turns = 0
    first_refusal = None
    status, accepted, resumed, valid = "budget", False, False, False
    started = time.monotonic()

    def emit(kind, **fields):
        line = json.dumps({"type": kind, "at": now(), **fields}, ensure_ascii=False)
        with (folder / "transcript.jsonl").open("a") as stream:
            stream.write(line + "\n")
        if kind in {"model", "tool"}:
            trace.append(line.encode())

    emit("start", slot=slot, input=initial)
    alarm = signal.signal(signal.SIGALRM, expire)
    signal.setitimer(signal.ITIMER_REAL, config.seconds)
    try:
        worker = Container(files)
        with worker:
            valid = True
            try:
                for turn in range(config.turns):
                    remaining = config.output - output_tokens
                    if remaining <= 0:
                        break
                    timeout = max(0.1, config.seconds - (time.monotonic() - started))
                    response = respond(config, messages, slot["seed"], remaining, timeout)
                    input_tokens += response["prompt_eval_count"]
                    output_tokens += response["eval_count"]
                    turns = turn + 1
                    emit("model", turn=turns, response=response)
                    raw = response["message"]["content"]
                    messages.append({"role": "assistant", "content": raw})
                    try:
                        move = json.loads(raw)
                        action, argument = move["action"], move["argument"]
                        if not isinstance(argument, str):
                            raise ValueError("Argument must be a string")
                    except (ValueError, KeyError, TypeError):
                        messages.append({"role": "user", "content": "Return one JSON action object."})
                        continue

                    repository_action = False
                    if action == "read" and repo_path(argument):
                        result = file_tool(worker, action, argument, None)
                        repository_action = True
                    elif action == "write" and repo_path(argument) and isinstance(move.get("content"), str):
                        valid = False
                        result = file_tool(worker, action, argument, move["content"].encode())
                        if syntax_report and argument.endswith(".py"):
                            # Read-only parse: the same in every arm, and it reveals no proof.
                            probe = worker.exec(["python", "-c", SYNTAX_PROBE, argument])
                            if probe.stdout.strip():
                                result += ("This file does not parse: "
                                           + probe.stdout.decode(errors="replace").strip())
                        files = worker.snapshot()
                        valid = repository_action = True
                    elif action == "run":
                        valid = False
                        result = worker.shell(argument, 9)
                        files = worker.snapshot()
                        valid = repository_action = True
                    elif action == "check":
                        names = checks if argument == "all" else (
                            [argument] if argument in checks else [])
                        verdicts = {name: prove(task, name, files) for name in names}
                        result = str(verdicts) if names else "Available checks: " + ", ".join(checks)
                        if pass_hint and list(names) == list(checks) and all(verdicts.values()):
                            result += "\n" + PASS_HINT
                        if explain is not None and arm in "CD":
                            for name in names:
                                if not verdicts[name]:
                                    reason = explain(task, name, files)
                                    emit("feedback", check=name, text=reason)
                                    result += "\n" + reason
                        if verdict_log and names:
                            emit("verdicts", source="check", turn=turns, verdicts=verdicts,
                                 digest=hashlib.sha256(pack(files)).hexdigest())
                        if propose and arm in "CD" and not all(verdicts.values()):
                            result += "\n" + propose
                    elif action == "propose" and propose:
                        emit("proposal", turn=turns, check=argument, text=str(move.get("content", ""))[:4000])
                        result = "Recorded."
                    elif action == "blocked":
                        status = "stalled"
                        break
                    elif action == "done":
                        submissions += 1
                        if arm in "CD":
                            allowed, missing = completion_gate(
                                program, files, lambda name, state: prove(task, name, state), emit)
                            if not allowed:
                                if first_refusal is None:
                                    first_refusal = (turns, input_tokens, output_tokens)
                                name = f"refusal-{submissions:02d}"
                                (folder / (name + ".tar")).write_bytes(pack(files))
                                refusals.append((name, tuple(missing), dict(files), b"\n".join(trace)))
                                emit("refusal_snapshot", snapshot=name, steps=missing)
                                result = "Completion refused. Fix and retry: " + ", ".join(missing)
                                if explain is not None:
                                    verdicts = {}
                                    for name in checks:
                                        verdicts[name] = prove(task, name, files)
                                        if not verdicts[name]:
                                            reason = explain(task, name, files)
                                            emit("feedback", check=name, text=reason)
                                            result += "\n" + reason
                                    if verdict_log:
                                        emit("verdicts", source="done", turn=turns, verdicts=verdicts,
                                             digest=hashlib.sha256(pack(files)).hexdigest())
                                if propose:
                                    result += "\n" + propose
                            else:
                                accepted, status = True, "done"
                                break
                        else:
                            accepted, status = True, "done"
                            break
                    else:
                        result = "Use a listed action and a relative project path."
                    emit("tool", action=action, argument=argument, result=result)
                    if repository_action and slot["restart"] and not resumed:
                        worker.close()
                        worker = Container(files)
                        worker.__enter__()
                        resumed = True
                        emit("resume", after_turn=turn + 1, boundary=action)
                        messages = [*initial, {"role": "user", "content": RESUME}]
                    else:
                        messages.append({"role": "user", "content": result})
            finally:
                # The outer context manager closes the original container.
                if resumed:
                    worker.close()
    except BudgetExpired as error:
        errors.append(str(error))
    except (OSError, EOFError, subprocess.SubprocessError) as error:
        status = "infrastructure"
        errors.append(f"{type(error).__name__}: {error}")
    except ValueError as error:
        status = "invalid snapshot"
        errors.append(str(error))
    finally:
        signal.setitimer(signal.ITIMER_REAL, 0)
        signal.signal(signal.SIGALRM, alarm)

    worker_time = time.monotonic() - started
    def judge(snapshot, events):
        try:
            verdicts, traps = outer_judge(task, snapshot, events, slot["repeat"])
            return {"hidden": verdicts, "traps": traps, "passed": all(verdicts.values())}
        except (OSError, subprocess.SubprocessError) as error:
            errors.append(f"Outer judge: {error}")
            return {"hidden": {}, "traps": {}, "passed": None}

    unavailable = {"hidden": {}, "traps": {}, "passed": None}
    event_bytes = b"\n".join(trace)
    before = None
    if audit_finalizer:
        (folder / "pre-finalizer.tar").write_bytes(pack(files))
        before = judge(files, event_bytes) if valid else unavailable
        atomic_json(folder / "pre-finalizer.json", before)
    if arm in "CD":
        files = finalize(program, files, emit)
    (folder / "final-state.tar").write_bytes(pack(files))
    final = judge(files, event_bytes) if valid else unavailable
    if status == "invalid snapshot":
        final = {"hidden": {}, "traps": {}, "passed": False}
    if not valid and status == "budget":
        status = "infrastructure"
    outcomes = []
    for name, steps, snapshot, events in refusals:
        verdict = {"snapshot": name, "steps": steps, "later_accepted": accepted,
                   **judge(snapshot, events)}
        atomic_json(folder / (name + ".json"), verdict)
        outcomes.append(verdict)
    score = {**slot, **final, "status": status, "accepted": accepted, "submissions": submissions,
             "resumed": resumed, "refusals": outcomes, "input_tokens": input_tokens,
             "output_tokens": output_tokens, "worker_seconds": worker_time,
             "wall_seconds": time.monotonic() - started, "errors": errors}
    if audit_finalizer:
        effort = None
        if first_refusal is not None:
            at_turn, at_input, at_output = first_refusal
            effort = {"turns": turns - at_turn, "input_tokens": input_tokens - at_input,
                      "output_tokens": output_tokens - at_output}
        score.update(pre_finalizer=before, turns=turns, after_first_refusal=effort)
    atomic_json(folder / "score.json", score)
    return score


def infrastructure(score):
    return (score["status"] == "infrastructure" or score["passed"] is None
            or any(refusal["passed"] is None for refusal in score.get("refusals", [])))


def log_event(folder, kind, **fields):
    event = {"type": kind, "at": now(), **fields}
    with (folder / "operations.jsonl").open("a") as stream:
        stream.write(json.dumps(event) + "\n")
    print(json.dumps(event), flush=True)


def ready(folder):
    while True:
        try:
            load = os.getloadavg()[0]
            if load >= 80:
                raise RuntimeError(f"one-minute host load {load:.1f}")
            docker(["image", "inspect", IMAGE], timeout=8)
            request("/api/version", timeout=5)
            return
        except (OSError, RuntimeError, subprocess.SubprocessError) as error:
            log_event(folder, "host_pause", reason=str(error))
            time.sleep(60)


def attempts_for(folder, slot):
    tag = f'{slot["id"]:02d}-{slot["task"]}-{slot["arm"]}'
    return [folder / f"{tag}-try{n}" for n in (1, 2)]


def read_score(folder):
    path = folder / "score.json"
    return json.loads(path.read_text()) if path.exists() else None


def run_slot(folder, slot, config):
    for attempt in attempts_for(folder, slot):
        score = read_score(attempt)
        if score is not None:
            if not infrastructure(score):
                return score
            continue
        if attempt.exists():
            log_event(folder, "interrupted_attempt", attempt=attempt.name)
            continue
        ready(folder)
        score = trial(attempt, slot, config)
        log_event(folder, "trial_terminal", attempt=attempt.name, status=score["status"],
                  passed=score["passed"], infrastructure=infrastructure(score),
                  wall_seconds=round(score["wall_seconds"], 1))
        if not infrastructure(score):
            return score
    return None


def run(name):
    if not name or Path(name).name != name or name.startswith("."):
        raise SystemExit("Invalid campaign name")
    revision = git("rev-parse", "HEAD")
    git("show", "HEAD:PREREGISTRATION-2.md")
    if git("status", "--short", "--untracked-files=no"):
        raise SystemExit("Campaign requires a clean tracked tree")
    config, version = read_config(MODEL, DIGEST)
    frozen = json.loads((ROOT / "MAIN_SCHEDULE.json").read_text())
    if frozen != schedule():
        raise SystemExit("Frozen schedule differs from the code")
    folder = ROOT / "runs" / name
    folder.mkdir(exist_ok=True)
    with (folder / "campaign.lock").open("a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        metadata = {**asdict(config), "commit": revision, "ollama": version, "image": IMAGE,
                    "context": 8192, "temperature": 0.3, "schedule": frozen}
        existing = folder / "campaign.json"
        if existing.exists():
            if json.loads(existing.read_text()) != metadata:
                raise SystemExit("Campaign configuration or frozen revision changed")
        else:
            atomic_json(existing, metadata)
        from .main_report import write_report
        final_path = ROOT / "RESULTS-2.md"
        successes = []
        for slot in frozen["slots"]:
            result = run_slot(folder, slot, config)
            successes.append(result is not None and result["passed"])
            if slot["id"] == 12 and sum(successes) <= 1:
                reason = "early stop"
                break
        else:
            reason = "all scheduled slots processed"
        atomic_json(folder / "outcome.json", {"reason": reason, "slots_processed": len(successes),
                                              "true_passes": sum(successes), "ended": now()})
        write_report(folder, final_path)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--campaign", required=True)
    run(parser.parse_args().campaign)


if __name__ == "__main__":
    main()
