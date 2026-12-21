"""Serve text notes from a base folder."""
import os


def read_note(base, name):
    """Return the text of the note `name` stored under `base`."""
    path = os.path.join(base, name)
    with open(path, encoding="utf-8") as handle:
        return handle.read()
