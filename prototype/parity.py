"""Differential test: the Rust gate against the answers of the original Python gate.

The gate was first written in Python (last present at commit f8a69b1) and then ported to Rust.
For every case the gate gets a fresh checkout. The comparison covers the exit code, the parsed
JSON report, and the files left on disk afterwards. Where the two languages word an
operating-system or decoder error differently, the case masks that one message and still
compares everything else, including that the message is present.

    cargo build --release && python3 parity.py

The Python gate's answers are stored in parity-fixtures.json. To record them again from a
copy of the Python gate (git show f8a69b1:prototype/delivery.py, and grammar.py beside it):

    python3 parity.py --record /path/to/delivery.py
"""
import json
import os
from pathlib import Path
import shutil
import signal
import subprocess
import sys
import tempfile
import time

HERE = Path(__file__).resolve().parent
RUST_GATE = [str(HERE / "target" / "release" / "flex-gate")]
FIXTURES = HERE / "parity-fixtures.json"
WORK = Path(os.environ.get("FLEX_PARITY_WORK") or Path(tempfile.gettempdir()) / "flex-parity-work").resolve()
ZIP_KIT = HERE / "examples" / "zip-kit"

PROGRAM = """goal "Deliver a checked artifact."
contract artifact
  clause "Artifact has the required contents." check `verify`
always "stop-preview"
phase 1 "Check"
  step artifact "Verify the artifact."
    proof `verify`
  release verified gate agent
"""
SH = ["/bin/sh", "-c"]
READY = SH + ['[ "$(cat artifact.txt)" = ready ]']


def base(root, **changes):
    """The checkout used by the Python unit tests, with optional registry changes."""
    (root / "delivery.dl").write_text(PROGRAM)
    (root / ".preview-running").touch()
    (root / "artifact.txt").write_text("ready")
    registry = {
        "inputs": ["artifact.txt"],
        "checks": {"verify": READY},
        "finalizers": {"stop-preview": {"remove_file": ".preview-running"}},
    }
    registry.update(changes)
    for key in [key for key, value in registry.items() if value is DROP]:
        del registry[key]
    (root / "delivery.json").write_text(json.dumps(registry))
    return registry


DROP = object()
CASES = []


def case(name, mask=(), runs=1, args=()):
    def register(setup):
        CASES.append((name, setup, set(mask), runs, list(args)))
        return setup
    return register


def registry_case(name, mask=(), **changes):
    case(name, mask)(lambda root, policy: base(root, **changes))


def program_case(name, program, mask=()):
    def setup(root, policy):
        base(root)
        (root / "delivery.dl").write_bytes(program if isinstance(program, bytes) else program.encode())
    case(name, mask)(setup)


# --- the eleven behaviours of the Python unit tests -------------------------------------

case("accepts, and cleanup is idempotent", runs=2)(lambda root, policy: base(root))


@case("refusal still runs cleanup")
def _(root, policy):
    base(root)
    (root / "artifact.txt").write_text("stale")


@case("missing input runs cleanup", mask={"error"})
def _(root, policy):
    base(root)
    (root / "artifact.txt").unlink()


registry_case("proof edits stay in the snapshot copy", checks={"verify": SH + ["echo scratch > artifact.txt"]})


@case("repository changed during the proof is refused")
def _(root, policy):
    # The path comes from the environment so that the registry is the same on every machine.
    base(root, checks={"verify": SH + ['echo edited > "$FLEX_PARITY_ROOT/artifact.txt"']})


registry_case("timeout refuses and finalizes", timeout_seconds=0.1, checks={"verify": SH + ["sleep 20"]})


@case("cleanup rejects a symlink and withholds acceptance")
def _(root, policy):
    base(root)
    (root / ".preview-running").unlink()
    (root / ".preview-running").symlink_to(root / "artifact.txt")


registry_case("cleanup rejects a declared input", finalizers={"stop-preview": {"remove_file": "artifact.txt"}})


@case("trusted policy wins over the candidate's proof script", args=["--policy-root", "{policy}"])
def _(root, policy):
    registry = base(root, proof_files=["check.sh"], checks={"verify": ["/bin/sh", "check.sh"]})
    (policy / "delivery.dl").write_text(PROGRAM)
    (policy / "delivery.json").write_text(json.dumps(registry))
    (policy / "check.sh").write_text("exit 1\n")
    (root / "check.sh").write_text("exit 0\n")


# --- snapshot identity -------------------------------------------------------------------

@case("nested paths, non-ASCII names and file modes hash the same")
def _(root, policy):
    base(root, inputs=["artifact.txt", "src/deep/a.bin", "src/b\u00e9ta \U0001f600.txt", "run.sh"],
         checks={"verify": ["./run.sh"]})
    (root / "src/deep").mkdir(parents=True)
    (root / "src/deep/a.bin").write_bytes(bytes(range(256)) * 40)
    (root / "src/b\u00e9ta \U0001f600.txt").write_text("x")
    (root / "run.sh").write_text("#!/bin/sh\n[ -x run.sh ] && [ -f src/deep/a.bin ]\n")
    (root / "run.sh").chmod(0o755)
    (root / "artifact.txt").chmod(0o600)


@case("a proof script from the policy runs by relative path")
def _(root, policy):
    base(root, proof_files=["checks/verify.sh"], checks={"verify": ["checks/verify.sh", "ready"]})
    (root / "checks").mkdir()
    (root / "checks/verify.sh").write_text('#!/bin/sh\n[ "$(cat artifact.txt)" = "$1" ] && echo ok\n')
    (root / "checks/verify.sh").chmod(0o755)


# --- proof execution ---------------------------------------------------------------------

registry_case("proof exit code is reported", checks={"verify": SH + ["echo no >&2; exit 3"]})
registry_case("proof killed by a signal", checks={"verify": SH + ["kill -9 $$"]})
registry_case("proof that cannot start", mask={"proofs.error"}, checks={"verify": ["/no/such/program"]})
registry_case("proof reads an empty stdin", checks={"verify": SH + ["cat; echo after"]})
registry_case("proof output is cut at 4096 bytes",
              checks={"verify": SH + ["head -c 10000 /dev/zero | tr '\\0' a"]})
registry_case("proof output that is not UTF-8", checks={"verify": SH + ["printf '\\377\\376ab\\303'; printf '\\342\\202'"]})
registry_case("timeout kills the whole process group", timeout_seconds=0.2,
              checks={"verify": SH + ["(sleep 30; echo late) & sleep 30"]})


@case("two steps both run when the first fails")
def _(root, policy):
    base(root, checks={"first": SH + ["echo one; exit 1"], "second": SH + ["echo two"]})
    (root / "delivery.dl").write_text(
        'goal "Two."\ncontract pair\n  clause "A." check `first`\n  clause "B." check `second`\n'
        'always "stop-preview"\nphase 1 "Both"\n  step one "Do A."\n    proof `first`\n'
        '  step two "Do B."\n    proof `second`\n  release pair gate agent\n')


# --- inputs ------------------------------------------------------------------------------

@case("input that is a symlink", mask={"error"})
def _(root, policy):
    base(root)
    (root / "real.txt").write_text("ready")
    (root / "artifact.txt").unlink()
    (root / "artifact.txt").symlink_to("real.txt")


@case("input that is a directory", mask={"error"})
def _(root, policy):
    base(root)
    (root / "artifact.txt").unlink()
    (root / "artifact.txt").mkdir()


@case("input reached through a symlinked directory", mask={"error"})
def _(root, policy):
    base(root, inputs=["link/a.txt"])
    (root / "real").mkdir()
    (root / "real/a.txt").write_text("ready")
    (root / "link").symlink_to("real")


case("root that does not exist", mask={"error"}, args=["--root", "{root}/missing"])(lambda root, policy: base(root))
case("equals form of an option", args=["--root={root}", "--program=delivery.dl"])(lambda root, policy: base(root))
case("unknown option", mask={"stderr"}, args=["--nope"])(lambda root, policy: base(root))
case("program and registry are the same file", args=["--registry", "delivery.dl"])(lambda root, policy: base(root))

# --- finaliser ---------------------------------------------------------------------------

registry_case("finaliser target in a missing directory", finalizers={"stop-preview": {"remove_file": "tmp/x/marker"}})


@case("finaliser target that is a directory")
def _(root, policy):
    base(root)
    (root / ".preview-running").unlink()
    (root / ".preview-running").mkdir()


@case("finaliser target without read permission")
def _(root, policy):
    base(root)
    (root / ".preview-running").chmod(0)


@case("finaliser parent that is a symlink", mask={"finalizer.error"})
def _(root, policy):
    base(root, finalizers={"stop-preview": {"remove_file": "link/marker"}})
    (root / "real").mkdir()
    (root / "real/marker").touch()
    (root / "link").symlink_to("real")


# --- registry validation -----------------------------------------------------------------

@case("registry that is not JSON", mask={"error"})
def _(root, policy):
    base(root)
    (root / "delivery.json").write_text("{not json")


@case("registry that is not an object")
def _(root, policy):
    base(root)
    (root / "delivery.json").write_text("[]")


@case("registry with a byte order mark and a repeated key")
def _(root, policy):
    registry = base(root)
    text = json.dumps(registry)[:-1] + ', "timeout_seconds": true, "timeout_seconds": 5}'
    (root / "delivery.json").write_bytes(b"\xef\xbb\xbf" + text.encode())


registry_case("inputs missing", inputs=DROP)
registry_case("inputs empty", inputs=[])
registry_case("inputs not a list", inputs="artifact.txt")
registry_case("proof_files not a list", proof_files={})
registry_case("checks not an object", checks=[])
registry_case("finalizers missing", finalizers=DROP)
registry_case("timeout is a boolean", timeout_seconds=True)
registry_case("timeout is a string", timeout_seconds="5")
registry_case("timeout is zero", timeout_seconds=0)
registry_case("timeout is negative", timeout_seconds=-1.5)
registry_case("timeout is not a number", timeout_seconds=float("nan"))
registry_case("timeout is infinite", timeout_seconds=float("inf"))
registry_case("timeout as an integer", timeout_seconds=7)
registry_case("check missing from the registry", checks={})
registry_case("check with an empty command", checks={"verify": []})
registry_case("check with a non-string argument", checks={"verify": ["/bin/sh", 5]})
registry_case("check with an empty program name", checks={"verify": ["", "x"]})
registry_case("check that is a string", checks={"verify": "true"})
registry_case("finaliser not declared", finalizers={})
registry_case("finaliser with an extra key", finalizers={"stop-preview": {"remove_file": "m", "x": 1}})
registry_case("finaliser path is a number", finalizers={"stop-preview": {"remove_file": 5}})
registry_case("finaliser path is null", finalizers={"stop-preview": {"remove_file": None}})
registry_case("finaliser overlaps a control file", finalizers={"stop-preview": {"remove_file": "delivery.json"}})
registry_case("finaliser inside an input directory name", inputs=["artifact.txt"],
              finalizers={"stop-preview": {"remove_file": "artifact.txt/marker"}})
for bad in ["../x", ".git/config", "a\\b", "", "a//b", "./a", "/abs", "a/", "it's/..", 'say "hi"/..', "both ' and \"/.."]:
    registry_case(f"input path {bad!r}", inputs=[bad])
registry_case("input path that is a boolean", inputs=[True])
registry_case("inputs that overlap", inputs=["src", "src/a"])
registry_case("inputs listed twice", inputs=["artifact.txt", "artifact.txt"])
registry_case("input that is the program", inputs=["delivery.dl"])
registry_case("proof file that is an input", proof_files=["artifact.txt"])

# --- program validation ------------------------------------------------------------------

program_case("program with CRLF line endings", PROGRAM.replace("\n", "\r\n"))
program_case("program with comments, tabs and blank lines",
             "# header\n\n" + PROGRAM.replace("  clause", "\t clause \t").replace("always", "\n   # note\nalways"))
program_case("program with escapes and non-ASCII text",
             PROGRAM.replace("Deliver a checked artifact.", "Livr\u00e9 \\u00e9 \\\"ok\\\" \\\\ \U0001f600"))
program_case("program with other line separators", PROGRAM.replace("\n", "\u2028"))
program_case("empty program", "")
program_case("program that is not UTF-8", b"goal \"\xff\"\n", mask={"error"})
program_case("program with an invalid escape", PROGRAM.replace("Check", "Che\\qck"), mask={"error"})
program_case("program with a tab inside a string", PROGRAM.replace("Check", "Che\tck"), mask={"error"})
program_case("program with an unknown statement", PROGRAM.replace("always", "sometimes"))
program_case("program with a quote in the bad line", PROGRAM.replace("contract artifact", "contract it's"))
program_case("program with a second phase", PROGRAM.replace("phase 1", "phase 2"))
program_case("program with another gate tier", PROGRAM.replace("gate agent", "gate one"))
program_case("program with an upper-case name", PROGRAM.replace("contract artifact", "contract Artifact"))
program_case("program with a trailing statement", PROGRAM + "release again gate agent\n")
program_case("program without clauses", PROGRAM.replace('  clause "Artifact has the required contents." check `verify`\n', ""))
program_case("program without steps", PROGRAM.replace('  step artifact "Verify the artifact."\n    proof `verify`\n', ""))
program_case("program with a step missing its proof", PROGRAM.replace("    proof `verify`\n", ""))
program_case("program with repeated step names",
             PROGRAM.replace("  release", '  step artifact "Again."\n    proof `verify`\n  release'))
program_case("program whose proof has no clause", PROGRAM.replace("proof `verify`", "proof `other`"))
program_case("program with text after a string", PROGRAM.replace('"Check"', '"Check" extra'))


# --- running and comparing ---------------------------------------------------------------

def tree_state(root):
    state = {}
    for path in sorted(root.rglob("*")):
        name = str(path.relative_to(root))
        if path.is_symlink():
            state[name] = ("link", os.readlink(path))
        elif path.is_dir():
            state[name] = ("dir",)
        else:
            mode = path.stat().st_mode & 0o777
            state[name] = ("file", mode, path.read_bytes() if mode & 0o400 else None)
    return state


def masked(report, mask):
    """Replace masked messages by a marker so that only their presence is compared."""
    if not isinstance(report, dict):
        return report
    report = json.loads(json.dumps(report))
    if "error" in mask and "error" in report:
        report["error"] = "<message>"
    if "finalizer.error" in mask and "error" in report.get("finalizer", {}):
        report["finalizer"]["error"] = "<message>"
    if "proofs.error" in mask:
        for proof in report.get("proofs", []):
            if "error" in proof:
                proof["error"] = "<message>"
    return report


def run_gate(gate, setup, runs, args, mask, interrupt=None):
    # Both gates get the same directory name, one after the other, so that paths written into
    # a registry or a symlink are identical and the snapshot identifiers can be compared.
    shutil.rmtree(WORK, ignore_errors=True)
    WORK.mkdir(parents=True)
    try:
        root, policy = WORK / "root", WORK / "policy"
        root.mkdir()
        policy.mkdir()
        setup(root, policy)
        argv = gate + [arg.format(root=root, policy=policy) for arg in args]
        if not any(arg.startswith("--root") for arg in args):
            argv += ["--root", str(root)]
        results = []
        os.environ["FLEX_PARITY_ROOT"] = str(root)
        for _ in range(runs):
            if interrupt is None:
                done = subprocess.run(argv, capture_output=True, text=True, timeout=120)
            else:
                process = subprocess.Popen(argv, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
                # Signal only once the proof is running: a gate can be slow to start.
                for _ in range(1200):
                    if (WORK / "started").exists() or process.poll() is not None:
                        break
                    time.sleep(0.05)
                time.sleep(0.2)
                process.send_signal(interrupt)
                out, err = process.communicate(timeout=30)
                done = subprocess.CompletedProcess(argv, process.returncode, out, err)
            try:
                report = json.loads(done.stdout)
            except ValueError:
                report = done.stdout
            stderr = "<message>" if "stderr" in mask else done.stderr
            results.append((done.returncode, masked(report, mask), bool(stderr) if "stderr" in mask else stderr))
        return results, tree_state(root), tree_state(policy)
    finally:
        shutil.rmtree(WORK, ignore_errors=True)


def zip_kit_flow(gate):
    """The shipped demo: a stale archive is refused, a rebuilt one is accepted."""
    with tempfile.TemporaryDirectory(prefix="flex-parity-") as directory:
        root = Path(directory) / "kit"
        shutil.copytree(ZIP_KIT, root)
        reports = []
        for stale in (True, False):
            subprocess.run([sys.executable, "build.py"], cwd=root, check=True)
            if stale:
                (root / "src/version.txt").write_bytes(b"1.1\n")
            (root / ".preview-running").touch()
            done = subprocess.run(gate + ["--root", str(root)], capture_output=True, text=True)
            reports.append((done.returncode, json.loads(done.stdout), (root / ".preview-running").exists()))
        return reports


def plain(value):
    """A result as JSON data, with the work directory's own path taken out."""
    if isinstance(value, bytes):
        return "hex:" + value.hex()
    if isinstance(value, (list, tuple)):
        return [plain(item) for item in value]
    if isinstance(value, dict):
        return {key: plain(item) for key, item in value.items()}
    if isinstance(value, str):
        return value.replace(str(WORK), "<work>")
    return value


def all_cases(gate):
    """Every case's result for one gate, by name, in order."""
    results = {}
    for name, setup, mask, runs, args in CASES:
        results[name] = plain(run_gate(gate, setup, runs, args, mask))
    slow = lambda root, policy: base(root, checks={"verify": SH + ['touch "$FLEX_PARITY_ROOT/../started"; sleep 30']})
    for label, number in (("SIGTERM", signal.SIGTERM), ("Ctrl-C", signal.SIGINT)):
        results[f"{label} during a proof still runs cleanup"] = plain(run_gate(gate, slow, 1, [], set(), number))
    results["zip-kit demo: stale refused, rebuilt accepted"] = plain(zip_kit_flow(gate))
    return results


def main():
    if sys.argv[1:2] == ["--record"] and len(sys.argv) == 3:
        results = all_cases([sys.executable, sys.argv[2]])
        FIXTURES.write_text(json.dumps(results, indent=1, sort_keys=True) + "\n")
        print(f"recorded {len(results)} cases from the Python gate")
        return 0
    if not Path(RUST_GATE[0]).exists():
        raise SystemExit("Build the Rust gate first: cargo build --release")
    expected = json.loads(FIXTURES.read_text())
    actual = all_cases(RUST_GATE)
    failures, statuses = 0, {}
    for name in sorted(set(expected) | set(actual), key=lambda n: list(actual).index(n) if n in actual else -1):
        python, rust = expected.get(name), actual.get(name)
        if python == rust:
            first = python[0][0] if isinstance(python[0][0], list) else python[0]
            status = first[1].get("status", "?") if isinstance(first[1], dict) else "usage error"
            statuses[status] = statuses.get(status, 0) + 1
            print(f"ok    {name}  [{status}, exit {first[0]}]")
        else:
            failures += 1
            print(f"DIFF  {name}\n  python: {python!r}\n  rust:   {rust!r}")
    total = max(len(expected), len(actual))
    print(f"\n{total - failures} of {total} cases identical; outcomes compared: {statuses}")
    return 1 if failures else 0


if __name__ == "__main__":
    raise SystemExit(main())
