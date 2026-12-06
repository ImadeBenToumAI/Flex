"""Build the offline quick-start kit from its source files."""
from pathlib import Path
from zipfile import ZipFile, ZipInfo

SOURCE = Path("src")
MEMBERS = (("VERSION.txt", "version.txt"), ("NOTICE.txt", "notice.txt"))

with ZipFile("release.zip", "w") as archive:
    for member, source in MEMBERS:
        archive.writestr(ZipInfo(member), (SOURCE / source).read_bytes())
