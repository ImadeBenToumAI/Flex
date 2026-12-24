"""The Flex step between product clauses and a Rattle library: refuse when a clause has no tagged statement.

    python3 -m runtime.rattle_cover REQUIREMENTS.dl LIBRARY_FOLDER

A statement is tagged by a comment line `clause R6` directly above it. This checks coverage only:
that the tagged statement is proved is the Rattle build's verdict, and that it says what the
clause says is a reader's.
"""
import re
import sys
from pathlib import Path


def cover(program, folder):
    clauses = re.findall(r'^\s*clause "(R\d+)\.', Path(program).read_text(), re.M)
    tags = {}
    for path in sorted(Path(folder).rglob("*")):
        if path.suffix in (".rt", ".antt") and "oracle" not in path.parts:
            for number, line in enumerate(path.read_text(errors="replace").splitlines(), 1):
                for name in re.findall(r"\bclause (R\d+)\b", line):
                    tags.setdefault(name, []).append(f"{path.relative_to(folder)}:{number}")
    return clauses, tags


def main():
    clauses, tags = cover(sys.argv[1], sys.argv[2])
    missing = [name for name in clauses if name not in tags]
    for name in clauses:
        print(name, len(tags.get(name, [])), " ".join(tags.get(name, [])[:6]))
    print("REFUSED: no tagged statement for " + ", ".join(missing) if missing else "COVERED")
    return 1 if missing else 0


if __name__ == "__main__":
    sys.exit(main())
