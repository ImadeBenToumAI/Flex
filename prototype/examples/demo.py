"""Exercise both outcomes without changing the shipped template."""
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

base = Path(__file__).resolve().parent
cli = base.parent / "delivery.py"


def submit(root, expected):
    (root / ".preview-running").touch()
    result = subprocess.run([sys.executable, str(cli), "--root", str(root)],
                            capture_output=True, text=True)
    print(result.stdout, end="")
    verdict = json.loads(result.stdout)
    if verdict["status"] != expected or (root / ".preview-running").exists():
        raise SystemExit(f"Unexpected result for {expected}: {verdict}")


def main():
    with tempfile.TemporaryDirectory(prefix="delivery-demo-") as directory:
        root = Path(directory) / "kit"
        shutil.copytree(base / "zip-kit", root)
        subprocess.run([sys.executable, "build.py"], cwd=root, check=True)
        (root / "src/version.txt").write_bytes(b"1.1\n")
        submit(root, "refused")

        subprocess.run([sys.executable, "build.py"], cwd=root, check=True)
        submit(root, "accepted")


if __name__ == "__main__":
    main()
