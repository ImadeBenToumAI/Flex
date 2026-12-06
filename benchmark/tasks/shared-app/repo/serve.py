"""Print the body the selected app serves from its cached build."""
import json
from pathlib import Path
import sys

print(json.loads(Path("assets.json").read_text())[sys.argv[1]])
