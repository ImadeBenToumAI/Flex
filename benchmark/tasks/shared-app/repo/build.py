"""Build the two views from shared templates."""
import json
from pathlib import Path

templates = json.loads(Path("templates.json").read_text())
Path("assets.json").write_text(json.dumps(templates))
