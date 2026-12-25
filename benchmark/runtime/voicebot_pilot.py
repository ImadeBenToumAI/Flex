"""Uncounted pilot for the voice-bot product task: real models, not evidence.

    python3 -m runtime.voicebot_pilot OUT BACKEND:MODEL [--arm A|C] [--core] [--explain] [--seed N]

BACKEND is `ollama` (local runner) or `azure` (an OpenAI-compatible endpoint: its address in
FLEX_AOAI_URL, its key in FLEX_AOAI_KEY; add `:plain` after the model when the endpoint refuses a
temperature and a seed). Arm A has no checks and no gate; arm C is gated by the scripted calls.
"""
import argparse
import json
from pathlib import Path
import os
import time

from calibration.run import Config
from .backends import Model, responder
from .main_campaign import trial
from . import voicebot_task as task


# Group B of pilot 14. Fixed text; it names no proof and says nothing about any fix.
PROPOSE = ("Before you change any file, reply once with the action 'propose': as argument the name of one "
           "failing proof, as content the precise change you will make (the file, the function, what changes) "
           "and which line of the report above it answers. Then apply that change and check or submit again.")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("out")
    parser.add_argument("model")
    parser.add_argument("--arm", default="C")
    parser.add_argument("--core", action="store_true")
    parser.add_argument("--explain", action="store_true")
    parser.add_argument("--gate", default="old", choices=task.LEVELS)
    parser.add_argument("--propose", action="store_true", help="group B: ask for a stated fix after each refusal")
    parser.add_argument("--verdict-log", action="store_true")
    parser.add_argument("--seed", type=int, default=990201)
    parser.add_argument("--turns", type=int, default=40)
    parser.add_argument("--output", type=int, default=60000)
    parser.add_argument("--seconds", type=int, default=1800)
    args = parser.parse_args()
    backend, name, *flags = args.model.split("|")
    if backend == "azure":
        model = Model("pilot", "openai", name, base_url=os.environ["FLEX_AOAI_URL"], key_env="FLEX_AOAI_KEY",
                      key_header="api-key", tokens_field="max_completion_tokens", plain="plain" in flags, paid=True)
    else:
        model = Model("pilot", "ollama", name, reply="schema")
    slot = {"id": 0, "task": "voicebot", "arm": args.arm, "proofs": "scripted", "repeat": 0,
            "seed": args.seed, "restart": False, "model": name}
    folder = Path(args.out)
    folder.parent.mkdir(parents=True, exist_ok=True)
    started = time.time()
    score = trial(folder, slot, Config(name, "", args.turns, args.output, args.seconds), responder(model),
                  proof_policy=task.gate, audit_finalizer=True,
                  workload=task.workload_for(args.gate, args.core), syntax_report=True, pass_hint=True,
                  explain=task.explainer(args.gate != "old") if args.explain or args.gate != "old" else None,
                  propose=PROPOSE if args.propose else None, verdict_log=args.verdict_log)
    hidden = score.get("hidden") or {}
    keep = ("status", "accepted", "passed", "submissions", "turns", "input_tokens", "output_tokens", "errors")
    print(json.dumps({"model": name, "backend": backend, "arm": args.arm, "core": args.core, "explain": args.explain, "gate": args.gate, "propose": args.propose,
                      "seed": args.seed, "seconds": round(time.time() - started),
                      **{key: score.get(key) for key in keep}, "refusals": len(score["refusals"]),
                      "failed": sorted(test for test, ok in hidden.items() if not ok), "tests": len(hidden)}))


if __name__ == "__main__":
    main()
