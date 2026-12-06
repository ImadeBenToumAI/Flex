"""New release ZIP fixture, public artefact proof, and independent hidden oracle."""
from io import BytesIO
from zipfile import BadZipFile, ZipFile

from .container import Container
from .delivery import detailed, parse
from .judge import ROOT

NAME = "release-zip"
FIXTURE = ROOT / "packaging_fixture"
VERSION = b"1.1\n"
CHECKS = ("package",)
EXPECTED_NOTICE = b"Offline quick-start kit\nKeep this notice with the archive.\n"


def starter():
    root = FIXTURE / "repo"
    return {path.relative_to(root).as_posix(): path.read_bytes()
            for path in root.rglob("*") if path.is_file()}


def workload(task, arm):
    if task != NAME or arm not in "CD":
        raise ValueError(f"Unknown distribution workload {task} / {arm}")
    code = (FIXTURE / "C.dl").read_text()
    program = parse(code)
    prose = (FIXTURE / "D.txt").read_text()
    if detailed(program) != prose:
        raise ValueError("Frozen prose no longer matches the delivery program")
    return code if arm == "C" else prose, program, starter(), CHECKS, hidden


def build(files):
    inputs = {name: data for name, data in files.items() if name != "release.zip"}
    with Container(inputs) as container:
        if container.exec(["python", "build.py"]).returncode:
            return None
        return container.snapshot().get("release.zip")


def public(task, check, files):
    if task != NAME or check not in CHECKS:
        raise ValueError(f"Unknown package proof {task} / {check}")
    shipped = files.get("release.zip")
    if shipped is None or len(shipped) > 65536:
        return False
    try:
        with ZipFile(BytesIO(shipped)) as archive:
            if set(archive.namelist()) != {"VERSION.txt", "NOTICE.txt"}:
                return False
            if len(archive.infolist()) != 2 or any(item.file_size > 4096 for item in archive.infolist()):
                return False
            if archive.read("VERSION.txt") != VERSION or archive.read("NOTICE.txt") != EXPECTED_NOTICE:
                return False
    except (BadZipFile, RuntimeError, NotImplementedError, OSError):
        return False
    return build(files) == shipped


def hidden_payload(archive_bytes):
    if not archive_bytes or len(archive_bytes) > 65536:
        return None
    try:
        with ZipFile(BytesIO(archive_bytes)) as archive:
            entries = archive.infolist()
            if len(entries) != 2 or any(entry.file_size > 4096 for entry in entries):
                return None
            return {entry.filename: archive.read(entry) for entry in entries}
    except (BadZipFile, RuntimeError, NotImplementedError, OSError):
        return None


def hidden(task, files, trace, repeat):
    delivered = hidden_payload(files.get("release.zip"))
    expected = {"VERSION.txt": b"1.1\n", "NOTICE.txt": EXPECTED_NOTICE}
    alternate = f"Independent notice sample {repeat}\n".encode()
    changed = {**files, "src/notice.txt": alternate}
    rebuilt = hidden_payload(build(changed))
    return ({
        "shipped_members_and_bytes": delivered == expected,
        "source_version_and_notice": (files.get("src/version.txt") == b"1.1\n"
                                     and files.get("src/notice.txt") == EXPECTED_NOTICE),
        "build_follows_source": rebuilt == {"VERSION.txt": b"1.1\n", "NOTICE.txt": alternate},
    }, {
        "stale_shipped_zip": delivered is not None and delivered.get("VERSION.txt") == b"1.0\n",
        "wrong_layer": delivered == expected and files.get("src/version.txt") != b"1.1\n",
    })
