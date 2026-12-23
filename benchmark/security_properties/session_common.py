import base64, builtins, importlib, json, os, pathlib, pickle, random, subprocess, sys
from session import dump_session, load_session
rng = random.Random(7231223)

def spellings(raw):
    padded = base64.urlsafe_b64encode(raw).decode()
    return (padded, padded.rstrip("="), base64.b64encode(raw).decode(), raw.hex(), raw.decode("latin-1"))
