"""Development pilot for the security campaign: real models, off-schedule seeds, not evidence.

It exists because campaign 4 was frozen after tests with scripted workers only, and no model
then drove the loop to a submission. A pilot run is disclosed in the next preregistration and
its trials are never counted.

    python3 -m runtime.security_pilot OUT MODEL[:REPLY] [--task notes] [--arm C] [--proofs reported]
        [--seed 990001] [--syntax] [--hint] [--turns 40] [--output 3600] [--seconds 3600]
"""
import argparse
import json
from pathlib import Path
import time

from calibration.run import Config
from .backends import Model, responder
from .main_campaign import trial
from . import security_oracle
from .security_task import POLICIES, core_workload, core_workload2, workload


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("out")
    parser.add_argument("model")
    parser.add_argument("--task", default="notes")
    parser.add_argument("--arm", default="C")
    parser.add_argument("--proofs", default="reported")
    parser.add_argument("--seed", type=int, default=990001)
    parser.add_argument("--syntax", action="store_true")
    parser.add_argument("--hint", action="store_true")
    parser.add_argument("--explain", nargs="?", const="thin", choices=("thin", "rich"))
    parser.add_argument("--core", nargs="?", const=1, type=int, choices=(1, 2))
    parser.add_argument("--turns", type=int, default=40)
    parser.add_argument("--output", type=int, default=3600)
    parser.add_argument("--seconds", type=int, default=3600)
    args = parser.parse_args()
    name, _, reply = args.model.partition("|")
    model = Model("pilot", "ollama", name, reply=reply or "schema")
    slot = {"id": 0, "task": args.task, "arm": args.arm, "proofs": args.proofs, "repeat": 0,
            "seed": args.seed, "restart": False, "model": name}
    folder = Path(args.out)
    folder.parent.mkdir(parents=True, exist_ok=True)
    started = time.time()
    score = trial(folder, slot, Config(name, "", args.turns, args.output, args.seconds),
                  responder(model), proof_policy={**POLICIES, **security_oracle.POLICIES}[args.proofs],
                  audit_finalizer=True, workload={None: workload, 1: core_workload, 2: core_workload2}[args.core], syntax_report=args.syntax, pass_hint=args.hint,
                  explain={"thin": security_oracle.EXPLAIN, "rich": security_oracle.RICH}[args.explain][args.proofs]
                  if args.explain else None)
    keep = ("status", "accepted", "passed", "submissions", "turns", "output_tokens", "errors")
    print(json.dumps({"model": args.model, "task": args.task, "arm": args.arm,
                      "proofs": args.proofs, "syntax": args.syntax, "hint": args.hint,
                      "explain": args.explain, "core": args.core, "seed": args.seed,
                      "seconds": round(time.time() - started),
                      **{key: score.get(key) for key in keep},
                      "refusals": len(score["refusals"])}))


if __name__ == "__main__":
    main()
