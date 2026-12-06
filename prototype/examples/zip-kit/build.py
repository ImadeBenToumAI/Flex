"""Produce a byte-reproducible distribution archive."""
from pathlib import Path
from zipfile import ZipFile, ZipInfo

with ZipFile("release.zip", "w") as archive:
    for source in ("version.txt", "notice.txt"):
        archive.writestr(ZipInfo(source.upper()), (Path("src") / source).read_bytes())
