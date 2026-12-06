"""Run named proofs against a snapshot, then apply a declared finalizer."""

import argparse
from contextlib import contextmanager
import hashlib
import json
import math
import os
from pathlib import Path
import signal
import stat
import subprocess
import tempfile

from grammar import parse


def repo_path(value):
    if (not isinstance(value, str) or not value or "\\" in value
            or "\0" in value or any(part in {"", ".", "..", ".git"} for part in value.split("/"))):
        raise ValueError(f"Expected a relative repository file path: {value!r}")
    return value


class Tree:
    def __init__(self, root):
        self.root = root.resolve(strict=True)

    @contextmanager
    def parent(self, name):
        *parts, leaf = repo_path(name).split("/")
        flags = os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW
        directory = os.open(self.root, flags)
        try:
            for part in parts:
                child = os.open(part, flags, dir_fd=directory)
                os.close(directory)
                directory = child
            yield directory, leaf
        finally:
            os.close(directory)

    def read(self, name):
        with self.parent(name) as (directory, leaf):
            descriptor = os.open(leaf, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK, dir_fd=directory)
            with os.fdopen(descriptor, "rb") as stream:
                info = os.fstat(stream.fileno())
                if not stat.S_ISREG(info.st_mode):
                    raise ValueError(f"Expected a regular file: {name}")
                return stream.read(), stat.S_IMODE(info.st_mode) & 0o777

    def cleanup(self, name):
        try:
            with self.parent(name) as (directory, leaf):
                info = os.stat(leaf, dir_fd=directory, follow_symlinks=False)
                if not stat.S_ISREG(info.st_mode):
                    raise ValueError(f"Finalizer target must be a regular file: {name}")
                os.unlink(leaf, dir_fd=directory)
                return "removed"
        except FileNotFoundError:
            return "already absent"


def overlaps(left, right):
    return left == right or left.startswith(right + "/") or right.startswith(left + "/")


def load(tree, policy, program_path, registry_path):
    if program_path == registry_path:
        raise ValueError("Program and registry must be separate files")
    controls = {name: policy.read(name) for name in (program_path, registry_path)}
    program = parse(controls[program_path][0].decode("utf-8"))
    registry = json.loads(controls[registry_path][0])
    if not isinstance(registry, dict):
        raise ValueError("Expected a JSON registry object")
    inputs = registry.get("inputs")
    proof_files = registry.get("proof_files", [])
    checks = registry.get("checks")
    finalizers = registry.get("finalizers")
    timeout = registry.get("timeout_seconds", 30)
    if not isinstance(inputs, list) or not inputs:
        raise ValueError("Registry inputs must be a nonempty array of file paths")
    if not isinstance(proof_files, list):
        raise ValueError("Registry proof_files must be an array of file paths")
    if not isinstance(checks, dict) or not isinstance(finalizers, dict):
        raise ValueError("Registry checks and finalizers must be objects")
    if type(timeout) not in (int, float) or not math.isfinite(timeout) or timeout <= 0:
        raise ValueError("Registry timeout_seconds must be finite and positive")

    inputs = [repo_path(name) for name in inputs]
    policy_paths = [*controls, *(repo_path(name) for name in proof_files)]
    names = [*inputs, *policy_paths]
    if any(overlaps(left, right) for index, left in enumerate(names) for right in names[index + 1:]):
        raise ValueError("Input and policy paths must be distinct and nonoverlapping")
    for _, _, check in program.steps:
        command = checks.get(check)
        if (not isinstance(command, list) or not command or
                any(not isinstance(arg, str) or "\0" in arg for arg in command) or not command[0]):
            raise ValueError(f"Proof {check!r} needs a nonempty argument array")
    cleanup = finalizers.get(program.finalizer)
    if not isinstance(cleanup, dict) or set(cleanup) != {"remove_file"}:
        raise ValueError(f"Finalizer {program.finalizer!r} needs a remove_file path")
    target = repo_path(cleanup["remove_file"])
    all_paths = {**dict.fromkeys(inputs, tree), **dict.fromkeys(policy_paths, policy)}
    if any(overlaps(target, name) for name in all_paths):
        raise ValueError("Finalizer target overlaps an input or a control file")
    return program, controls, all_paths, checks, target, timeout


def capture(paths):
    return {name: tree.read(name) for name, tree in paths.items()}


def digest(files):
    entries = [(name, mode, hashlib.sha256(data).hexdigest())
               for name, (data, mode) in sorted(files.items())]
    return hashlib.sha256(json.dumps(entries).encode()).hexdigest()


def run_proof(argv, files, timeout):
    with tempfile.TemporaryDirectory(prefix="delivery-proof-") as workdir:
        for name, (data, mode) in files.items():
            path = Path(workdir) / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(data)
            path.chmod(mode)
        with tempfile.TemporaryFile() as output:
            try:
                with subprocess.Popen(argv, cwd=workdir, stdin=subprocess.DEVNULL,
                                      stdout=output, stderr=subprocess.STDOUT,
                                      start_new_session=True) as process:
                    try:
                        exit_code = process.wait(timeout=timeout)
                    except (subprocess.TimeoutExpired, KeyboardInterrupt):
                        try:
                            os.killpg(process.pid, signal.SIGKILL)
                        except ProcessLookupError:
                            pass
                        raise
                info = {"passed": exit_code == 0, "exit_code": exit_code}
            except subprocess.TimeoutExpired:
                info = {"passed": False, "error": "proof timed out"}
            except OSError as error:
                info = {"passed": False, "error": str(error)}
            output.seek(0)
            info["output"] = output.read(4096).decode("utf-8", errors="replace")
            return info


def submit(tree, program_path, registry_path, policy=None):
    if policy is None:
        policy = tree
    program, controls, paths, checks, target, timeout = load(tree, policy, program_path, registry_path)
    report = {"release": program.release, "status": "error", "proofs": []}
    try:
        submitted = capture(paths)
        if any(submitted[name] != data for name, data in controls.items()):
            raise ValueError("Program or registry changed while loading")
        report["snapshot_sha256"] = digest(submitted)
        for step, _, check in program.steps:
            result = run_proof(checks[check], submitted, timeout)
            report["proofs"].append({"step": step, "check": check, **result})
        report["status"] = "accepted" if all(proof["passed"] for proof in report["proofs"]) else "refused"
    except (OSError, ValueError, KeyboardInterrupt) as error:
        report["error"] = str(error) or "interrupted"
    finally:
        try:
            report["finalizer"] = {"path": target, "status": tree.cleanup(target)}
        except (OSError, ValueError, KeyboardInterrupt) as error:
            report["finalizer"] = {"path": target, "status": "failed", "error": str(error) or "interrupted"}
            report["status"] = "error"

    if report["status"] == "accepted":
        try:
            current = capture(paths)
        except (OSError, ValueError, KeyboardInterrupt) as error:
            report.update(status="refused", error=f"Could not verify the current snapshot: {error}")
        else:
            if current != submitted:
                report.update(status="refused", error="Inputs or control files changed after the snapshot")
    return report


def interrupt(_signal, _frame):
    raise KeyboardInterrupt


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=Path.cwd(), help="repository root")
    parser.add_argument("--policy-root", type=Path, help="trusted policy checkout, defaults to --root")
    parser.add_argument("--program", default="delivery.dl", help="program path relative to the policy root")
    parser.add_argument("--registry", default="delivery.json", help="registry path relative to the policy root")
    args = parser.parse_args()
    previous = signal.signal(signal.SIGTERM, interrupt)
    try:
        try:
            tree = Tree(args.root)
            policy = Tree(args.policy_root) if args.policy_root is not None else tree
            report = submit(tree, args.program, args.registry, policy)
        except (OSError, ValueError, KeyboardInterrupt) as error:
            report = {"status": "error", "error": str(error) or "interrupted"}
    finally:
        signal.signal(signal.SIGTERM, previous)
    print(json.dumps(report, indent=2))
    return {"accepted": 0, "refused": 1, "error": 2}[report["status"]]


if __name__ == "__main__":
    raise SystemExit(main())
