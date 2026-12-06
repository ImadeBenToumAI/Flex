"""Executable pilot subset of the delivery language."""
from dataclasses import dataclass
import hashlib
import json
import re
from typing import Callable

STRING = r'("(?:[^"\\]|\\.)*")'
NAME = r'([a-z][a-z0-9-]*)'
CHECK = r'`([a-z][a-z0-9-]*)`'


@dataclass(frozen=True)
class Program:
    goal: str
    contract: str
    clauses: tuple
    finalizer: str
    phase: str
    steps: tuple
    release: str


def parse(source):
    lines = iter(line.strip() for line in source.splitlines()
                 if line.strip() and not line.lstrip().startswith("#"))
    line = next(lines, "")

    def consume(pattern):
        nonlocal line
        match = re.fullmatch(pattern, line)
        if not match:
            raise ValueError(f"Unsupported delivery statement: {line!r}")
        line = next(lines, "")
        return match.groups()

    goal, = consume("goal " + STRING)
    contract, = consume("contract " + NAME)
    clauses = []
    while line.startswith("clause "):
        description, check = consume("clause " + STRING + " check " + CHECK)
        clauses.append((json.loads(description), check))
    finalizer, = consume("always " + STRING)
    phase, = consume("phase 1 " + STRING)
    steps = []
    while line.startswith("step "):
        name, body = consume("step " + NAME + " " + STRING)
        check, = consume("proof " + CHECK)
        steps.append((name, json.loads(body), check))
    release, = consume("release " + NAME + " gate agent")
    if line or not clauses or not steps or len({step[0] for step in steps}) != len(steps):
        raise ValueError("Expected one complete phase and unique step names")
    if {clause[1] for clause in clauses} != {step[2] for step in steps}:
        raise ValueError("Every contract check must have a step proof and vice versa")
    return Program(json.loads(goal), contract, tuple(clauses), json.loads(finalizer),
                   json.loads(phase), tuple(steps), release)


def detailed(program):
    clauses = "\n".join(f"- {description} (public check: {check})"
                        for description, check in program.clauses)
    steps = "\n".join(f"- {name}: {body} The proof is the public check {check}."
                      for name, body, check in program.steps)
    return (
        f"Goal: {program.goal}\n\n"
        f"The {program.contract} contract has these requirements:\n{clauses}\n\n"
        f"Phase 1 is {program.phase}. Complete these steps in order:\n{steps}\n\n"
        "A harness-owned public check is the proof for each step. Run the same "
        "named checks yourself when useful. Treat a proof as stale if any project "
        f"file has changed since it passed. Release {program.release} only when "
        "all current proofs pass. The release gate is agent-level with no human "
        f"signoff. On every exit: {program.finalizer}\n"
    )


def fingerprint(files):
    checksums = {name: hashlib.sha256(data).hexdigest() for name, data in files.items()}
    return hashlib.sha256(json.dumps(checksums, sort_keys=True).encode()).hexdigest()


class Gate:
    def __init__(self, program, check: Callable, emit: Callable):
        self.program = program
        self.check = check
        self.emit = emit
        self.proofs = {}

    def step(self, index, files):
        name, _, check = self.program.steps[index]
        digest = fingerprint(files)
        if not self.check(check, files):
            self.proofs.pop(name, None)
            self.emit("proof", step=name, check=check, passed=False, digest=digest)
            return False
        self.proofs[name] = digest
        self.emit("proof", step=name, check=check, passed=True, digest=digest)
        return True

    def stale(self, files):
        digest = fingerprint(files)
        return [name for name, _, _ in self.program.steps if self.proofs.get(name) != digest]

    def release(self, files):
        missing = self.stale(files)
        self.emit("release", release=self.program.release, refused_steps=missing)
        return not missing


def finalize(program, files, emit):
    """Run a trusted finalizer on an immutable worker-state copy."""
    if program.finalizer == "Record that the repository snapshot is sealed.":
        state = dict(files)
        holds = fingerprint(state) == fingerprint(files)
    elif program.finalizer == "Release the local preview lease by removing .preview-running.":
        state = {name: data for name, data in files.items() if name != ".preview-running"}
        holds = ".preview-running" not in state
    else:
        raise ValueError(f"Unregistered finalizer: {program.finalizer}")
    emit("finalizer", action=program.finalizer, holds=holds)
    return state
