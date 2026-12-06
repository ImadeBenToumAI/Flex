"""Parser for the prototype subset of Flex, a delivery language."""
from dataclasses import dataclass
import json
import re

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
