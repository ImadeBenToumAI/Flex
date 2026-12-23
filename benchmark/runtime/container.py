"""Fresh offline containers; worker snapshots contain only regular files."""
from io import BytesIO
from pathlib import PurePosixPath
import os
import subprocess
import tarfile
import uuid

IMAGE = "sha256:34386ef0cb081344d7ec1c103ba398e6e9f64e9ab3a1509accc92a4e24a07258"
MAX_STATE = 2 * 1024 * 1024
MAX_REPLY = 6000
# Only the pilot that ships a compiled core sets this: the work folder may then run a program.
WORK = "rw,nosuid,nodev,size=4194304,mode=1777" + (",exec" if os.environ.get("FLEX_WORK_EXEC") == "1" else "")


def docker(args, timeout=15, data=None, check=True):
    return subprocess.run(
        ["docker", *args], input=data, capture_output=True, timeout=timeout, check=check
    )


def pack(files):
    with BytesIO() as data:
        with tarfile.open(fileobj=data, mode="w") as archive:
            for name, content in sorted(files.items()):
                member = tarfile.TarInfo(name)
                member.size = len(content)
                member.mode = 0o644
                archive.addfile(member, BytesIO(content))
        return data.getvalue()


def unpack(data):
    files = {}
    total = 0
    with tarfile.open(fileobj=BytesIO(data), mode="r:") as archive:
        for member in archive:
            path = PurePosixPath(member.name)
            if path.is_absolute() or ".." in path.parts:
                raise ValueError("Invalid snapshot path")
            if member.isdir():
                continue
            if not member.isfile() or not path.parts:
                raise ValueError("Snapshot accepts regular files only")
            total += member.size
            if total > MAX_STATE or len(files) >= 500 or str(path) in files:
                raise ValueError("Invalid snapshot size or duplicate path")
            files[str(path)] = archive.extractfile(member).read()
    return files


class Container:
    def __init__(self, files):
        self.name = f"dl-pilot-{uuid.uuid4().hex}"
        self.files = files

    def __enter__(self):
        try:
            docker([
                "run", "--pull=never", "-d", "--name", self.name,
                "--network=none", "--read-only", "--cap-drop=ALL",
                "--security-opt=no-new-privileges", "--pids-limit=48",
                "--memory=192m", "--cpus=1", "--user=10001:10001",
                "--tmpfs=/work:" + WORK,
                "--tmpfs=/tmp:rw,nosuid,nodev,size=4194304,mode=1777",
                "--workdir=/work", "--env=HOME=/tmp", "--env=PYTHONDONTWRITEBYTECODE=1",
                IMAGE, "sleep", "1800",
            ])
            self.exec(["tar", "-xf", "-"], data=pack(self.files), check=True)
        except BaseException:
            self.close()
            raise
        return self

    def exec(self, argv, data=None, timeout=12, check=False):
        return docker(["exec", "-i", self.name, *argv], timeout, data, check)

    def shell(self, command, timeout):
        command = "ulimit -f 2048; { " + command + "\n} > /tmp/worker.log 2>&1"
        try:
            completed = self.exec(["timeout", "-k", "1", str(timeout), "sh", "-c", command],
                                  timeout=timeout + 3)
            output = self.exec(["head", "-c", str(MAX_REPLY), "/tmp/worker.log"])
            return f"exit {completed.returncode}\n" + output.stdout.decode(errors="replace")
        except subprocess.TimeoutExpired:
            return "tool timed out"

    def snapshot(self):
        return unpack(self.exec(["tar", "-cf", "-", "."], check=True).stdout)

    def close(self):
        docker(["rm", "-f", self.name], check=False)

    def __exit__(self, *_):
        self.close()
