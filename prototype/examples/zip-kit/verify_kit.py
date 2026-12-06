"""Check the deliverable, then rebuild it from source in the proof copy."""
from pathlib import Path
import subprocess
import sys
from zipfile import BadZipFile, ZipFile

artifact = Path("release.zip")
try:
    with ZipFile(artifact) as archive:
        if sorted(archive.namelist()) != ["NOTICE.TXT", "VERSION.TXT"]:
            sys.exit("release.zip has unexpected members")
        if archive.read("VERSION.TXT") != b"1.1\n":
            sys.exit("shipped version must be 1.1 followed by one LF")
        if archive.read("NOTICE.TXT") != b"Offline quick-start kit\nKeep this notice with the archive.\n":
            sys.exit("shipped notice differs from the release requirement")
except BadZipFile:
    sys.exit("release.zip is invalid")

shipped = artifact.read_bytes()
artifact.unlink()
subprocess.run([sys.executable, "build.py"], check=True)
if artifact.read_bytes() != shipped:
    sys.exit("shipped ZIP differs from a clean build of its source")
print("Shipped ZIP matches the required content and the clean build.")
