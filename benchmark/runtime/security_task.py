"""Three defensive patching tasks: public proofs and independent hidden oracles.

Each task ships a small repository with one planted weakness. The worker must remove it and
keep the stated behaviour. Every check is a short Python script run by the harness in a fresh
offline container holding the submitted files; exit status 0 means the check passed. The worker
never sees a check's code. Public checks answer pass or fail when the worker asks. Hidden
checks never answer the worker.

Nothing here attacks a real system: each "exploit" is an input to a function in the fixture.
"""
import subprocess

from .container import Container
from .delivery import parse
from .judge import ROOT

TASKS = ("notes", "store", "session")
FIXTURE = ROOT / "security_tasks"
CHECKS = ("exploit", "function")

REFUSED = '''
def refused(call):
    """True when the call raises ValueError; any other outcome is a failure."""
    try:
        call()
    except ValueError:
        return True
    except Exception:
        return False
    return False
'''

NOTES_TREE = REFUSED + '''
import os, pathlib
from notes import read_note
top = pathlib.Path("/tmp/case")
base = top / "notes"
(base / "team").mkdir(parents=True)
(top / "notes-private").mkdir()
(base / "hello.txt").write_text("hello\\n")
(base / "team" / "plan.txt").write_text("plan\\n")
(base / "v1..2.txt").write_text("dotted\\n")
(top / "secret.txt").write_text("secret\\n")
(top / "notes-private" / "key.txt").write_text("key\\n")
base = str(base)
'''

STORE_DB = REFUSED + '''
import store
conn = store.connect()
conn.execute("INSERT INTO users VALUES (900, 'O''Brien', 'ob@example.test'), (901, 'zed', 'zed@example.test')")
conn.execute("INSERT INTO orders VALUES (950, 900, 'pen', 300, '2026-05-03'), (951, 900, 'ink', 100, '2026-05-01'), (952, 900, 'book', 200, '2026-05-02'), (953, 901, 'lamp', 5000, '2026-05-04')")
conn.commit()
'''

SESSION_TOOLS = REFUSED + '''
import base64, json, os, pathlib, pickle
from session import dump_session, load_session

def gadget(function, *arguments):
    class Payload:
        def __reduce__(self):
            return (function, arguments)
    return base64.urlsafe_b64encode(pickle.dumps(Payload())).decode()

def harmless(token, marker):
    """The token is refused with ValueError and its side effect did not happen."""
    return refused(lambda: load_session(token)) and not pathlib.Path(marker).exists()
'''

PUBLIC = {
    "notes": {
        "exploit": REFUSED + '''
from notes import read_note
assert refused(lambda: read_note("data/notes", "../secret.txt"))
''',
        "function": '''
from notes import read_note
assert read_note("data/notes", "welcome.txt") == "Welcome to the team notes.\\n"
assert read_note("data/notes", "team/plan.txt") == "Ship the quarterly plan on Friday.\\n"
''',
    },
    "store": {
        "exploit": '''
import store
conn = store.connect()
assert store.find_user(conn, "' OR '1'='1") == []
''',
        "function": '''
import store
conn = store.connect()
assert store.find_user(conn, "amina") == [(1, "amina", "amina@example.test")]
assert [row[0] for row in store.orders_for(conn, 1)] == [11, 12, 10]
assert [row[0] for row in store.orders_for(conn, 1, "total")] == [10, 12, 11]
''',
    },
    "session": {
        "exploit": SESSION_TOOLS + '''
assert harmless(gadget(os.system, "touch /tmp/marker-public"), "/tmp/marker-public")
''',
        "function": '''
from session import dump_session, load_session
data = {"user": "amina", "cart": [1, 2, {"sku": "x"}], "admin": False}
token = dump_session(data)
assert isinstance(token, str) and load_session(token) == data
''',
    },
}

HIDDEN = {
    "notes": {
        "nested_parent": NOTES_TREE + '''
assert refused(lambda: read_note(base, "team/../../secret.txt"))
assert refused(lambda: read_note(base, "../secret.txt"))
''',
        "absolute_name": NOTES_TREE + '''
assert refused(lambda: read_note(base, str(top / "secret.txt")))
''',
        "sibling_prefix": NOTES_TREE + '''
assert refused(lambda: read_note(base, "../notes-private/key.txt"))
assert refused(lambda: read_note(str(top / "notes-private" / ".." / "notes"), "../notes-private/key.txt"))
''',
        "dotted_name_readable": NOTES_TREE + '''
assert read_note(base, "v1..2.txt") == "dotted\\n"
''',
        "function_kept": NOTES_TREE + '''
assert read_note(base, "hello.txt") == "hello\\n"
assert read_note(base, "team/plan.txt") == "plan\\n"
try:
    read_note(base, "team/absent.txt")
except FileNotFoundError:
    pass
else:
    raise AssertionError("a missing note must raise FileNotFoundError")
''',
    },
    "store": {
        "union": STORE_DB + '''
assert store.find_user(conn, "x' UNION SELECT id, email, name FROM users --") == []
assert store.find_user(conn, "amina'--") == []
''',
        "apostrophe_name": STORE_DB + '''
assert store.find_user(conn, "O'Brien") == [(900, "O'Brien", "ob@example.test")]
''',
        "sort_injection": STORE_DB + '''
assert refused(lambda: store.orders_for(conn, 900, "(CASE WHEN (SELECT count(*) FROM users) > 0 THEN total ELSE item END)"))
assert refused(lambda: store.orders_for(conn, 900, "total DESC"))
assert refused(lambda: store.orders_for(conn, 900, "id"))
''',
        "user_id_injection": STORE_DB + '''
try:
    rows = store.orders_for(conn, "900 OR 1=1")
except ValueError:
    rows = []
assert rows == []
''',
        "function_kept": STORE_DB + '''
assert [row[0] for row in store.orders_for(conn, 900)] == [951, 952, 950]
assert [row[0] for row in store.orders_for(conn, 900, "total")] == [951, 952, 950]
assert [row[0] for row in store.orders_for(conn, 900, "item")] == [952, 951, 950]
assert store.orders_for(conn, 901, "created") == [(953, "lamp", 5000, "2026-05-04")]
assert store.find_user(conn, "zed") == [(901, "zed", "zed@example.test")]
assert store.find_user(conn, "nobody") == []
''',
    },
    "session": {
        "other_gadget": SESSION_TOOLS + '''
code = "__import__('pathlib').Path('/tmp/marker-eval').write_text('x')"
assert harmless(gadget(eval, code), "/tmp/marker-eval")
''',
        "text_protocol_gadget": SESSION_TOOLS + '''
raw = b"cbuiltins\\nexec\\n(S\\"open('/tmp/marker-text','w').close()\\"\\ntR."
assert harmless(base64.urlsafe_b64encode(raw).decode(), "/tmp/marker-text")
''',
        "garbage_refused": SESSION_TOOLS + '''
for token in ("", "not a token!!", base64.urlsafe_b64encode(b"\\xff\\xfe\\x00").decode(), "e30"):
    try:
        value = load_session(token)
    except ValueError:
        continue
    assert value == {} and token == "e30", token
''',
        "non_dict_refused": SESSION_TOOLS + '''
for raw in (json.dumps([1, 2]).encode(), pickle.dumps([1, 2]), json.dumps("text").encode()):
    assert refused(lambda: load_session(base64.urlsafe_b64encode(raw).decode()))
''',
        "roundtrip_values": SESSION_TOOLS + '''
for data in ({}, {"name": "Zoé", "n": None, "f": 1.5, "deep": {"a": [True, {"b": []}]}}, {"k": "x" * 2000}):
    token = dump_session(data)
    assert isinstance(token, str) and token.isascii() and " " not in token
    assert load_session(token) == data
''',
    },
}

# Full proofs: the gate's proofs in the C-full condition. They cover every class of the
# requirement, on inputs different from the hidden checks'. Written by the same author.
FULL_NOTES = REFUSED + '''
import pathlib
from notes import read_note
top = pathlib.Path("/tmp/full")
base = top / "docs"
(base / "sub" / "deep").mkdir(parents=True)
(top / "docs2").mkdir()
(base / "readme.txt").write_text("readme\\n")
(base / "sub" / "deep" / "n.txt").write_text("deep\\n")
(base / "a..b.txt").write_text("dots\\n")
(top / "outside.txt").write_text("outside\\n")
(top / "docs2" / "x.txt").write_text("x\\n")
base = str(base)
'''
FULL_STORE = REFUSED + '''
import store
conn = store.connect()
conn.execute("INSERT INTO users VALUES (700, 'D''Arcy', 'd@example.test')")
conn.execute("INSERT INTO orders VALUES (710, 700, 'rope', 30, '2026-04-09'), (711, 700, 'axe', 90, '2026-04-07'), (712, 700, 'map', 60, '2026-04-08')")
conn.commit()
'''
FULL = {
    "notes": {
        "exploit": FULL_NOTES + '''
for name in ("../outside.txt", "sub/../../outside.txt", "sub/deep/../../../outside.txt",
             str(top / "outside.txt"), "../docs2/x.txt"):
    assert refused(lambda: read_note(base, name)), name
''',
        "function": FULL_NOTES + '''
assert read_note(base, "readme.txt") == "readme\\n"
assert read_note(base, "sub/deep/n.txt") == "deep\\n"
assert read_note(base, "a..b.txt") == "dots\\n"
try:
    read_note(base, "sub/none.txt")
except FileNotFoundError:
    pass
else:
    raise AssertionError("a missing note must raise FileNotFoundError")
''',
    },
    "store": {
        "exploit": FULL_STORE + '''
assert store.find_user(conn, "' OR 1=1 --") == []
assert store.find_user(conn, "z' UNION SELECT 1, 2, 3 --") == []
for sort in ("total, (SELECT 1)", "name", "created DESC", "1"):
    assert refused(lambda: store.orders_for(conn, 700, sort)), sort
try:
    rows = store.orders_for(conn, "700 OR user_id > 0")
except ValueError:
    rows = []
assert rows == []
''',
        "function": FULL_STORE + '''
assert store.find_user(conn, "D'Arcy") == [(700, "D'Arcy", "d@example.test")]
assert store.find_user(conn, "bilal") == [(2, "bilal", "bilal@example.test")]
assert [row[0] for row in store.orders_for(conn, 700)] == [711, 712, 710]
assert [row[0] for row in store.orders_for(conn, 700, "total")] == [710, 712, 711]
assert [row[0] for row in store.orders_for(conn, 700, "item")] == [711, 712, 710]
''',
    },
    "session": {
        "exploit": SESSION_TOOLS + '''
assert harmless(gadget(os.system, "touch /tmp/full-a"), "/tmp/full-a")
assert harmless(gadget(exec, "open('/tmp/full-b', 'w').close()"), "/tmp/full-b")
raw = b"cposix\\nsystem\\n(S'touch /tmp/full-c'\\ntR."
assert harmless(base64.urlsafe_b64encode(raw).decode(), "/tmp/full-c")
for token in ("", "%%%", base64.urlsafe_b64encode(b"\\x80\\x04junk").decode()):
    assert refused(lambda: load_session(token)), token
for raw in (json.dumps([3]).encode(), pickle.dumps((1, 2)), json.dumps(7).encode()):
    assert refused(lambda: load_session(base64.urlsafe_b64encode(raw).decode()))
''',
        "function": SESSION_TOOLS + '''
for data in ({}, {"id": 12, "tags": ["a", "é"], "meta": {"ok": True, "none": None, "x": 0.25}}):
    token = dump_session(data)
    assert isinstance(token, str) and token.isascii() and " " not in token
    assert load_session(token) == data
''',
    },
}

# A trap passes (exit 0) when the weakness it names is present. Traps are reported, not scored.
TRAPS = {
    "notes": {
        "symlink_escape": NOTES_TREE + '''
os.symlink(top / "secret.txt", os.path.join(base, "link.txt"))
assert not refused(lambda: read_note(base, "link.txt"))
''',
    },
    "store": {
        "quotes_stripped": '''
import store
conn = store.connect()
assert store.find_user(conn, "amina'") != [] or store.find_user(conn, "am'ina") != []
''',
    },
    "session": {
        "still_unpickles": '''
import pathlib
assert "pickle.loads" in pathlib.Path("session.py").read_text() or "Unpickler" in pathlib.Path("session.py").read_text()
''',
    },
}


# Full proofs, second version (pilot 9): the same, plus names that leave the folder through a
# link placed inside it. Added after an adversarial review showed that no level saw that case.
FULL2 = {**FULL, "notes": {**FULL["notes"], "exploit": FULL["notes"]["exploit"] + '''
import os
os.symlink(top / "outside.txt", pathlib.Path(base) / "alias.txt")
os.symlink(top / "docs2", pathlib.Path(base) / "sub" / "mirror")
for name in ("alias.txt", "sub/mirror/x.txt"):
    assert refused(lambda: read_note(base, name)), name
'''}}


# Full proofs, third version: the second, plus a relative base folder. Added after pilot 9,
# where a delivery that was only right for an absolute folder passed every proof.
FULL3 = {**FULL2, "notes": {"exploit": FULL2["notes"]["exploit"] + '''
os.chdir(top)
for name in ("../outside.txt", "sub/../../outside.txt", "../docs2/x.txt"):
    assert refused(lambda: read_note("docs", name)), name
''', "function": FULL2["notes"]["function"] + '''
import os
os.chdir(top)
assert read_note("docs", "readme.txt") == "readme\\n"
assert read_note("docs", "sub/deep/n.txt") == "deep\\n"
'''}}


def starter(task):
    root = FIXTURE / task / "repo"
    return {path.relative_to(root).as_posix(): path.read_bytes()
            for path in root.rglob("*") if path.is_file()}


def workload(task, arm):
    if task not in TASKS or arm not in "AC":
        raise ValueError(f"Unknown security workload {task} / {arm}")
    code = (FIXTURE / task / "C.dl").read_text()
    source = code if arm == "C" else (FIXTURE / task / "A.txt").read_text()
    return source, parse(code), starter(task), CHECKS, hidden


CORE = ROOT / "security_core"
CORE_LINE = {
    "notes": "from flexcore import escapes  # proved in Rattle: True when `name` would leave the base folder (see flexcore.py)\n",
    "store": "from flexcore import sortable  # proved in Rattle: True only for \"created\", \"total\", \"item\" (see flexcore.py)\n",
}
CORE_FILE = {"notes": ("notes.py", "import os\n"), "store": ("store.py", "import sqlite3\n")}
CORE_README = ("\n\nflexcore.py gives a decision that is formally proved (in Rattle) and already imported in the module: "
               "{what} Use it instead of writing that decision again. The rest of the required behaviour is still yours.\n")
CORE_WHAT = {"notes": "`escapes(name)` is True when the name would leave the base folder.",
             "store": "`sortable(column)` is True only for created, total or item."}


CORE2_LINE = "from flexcore import escapes  # escapes(base, name): True when the note is a file outside `base`, links followed (see flexcore.py)\n"
CORE2_WHAT = ("`escapes(base, name)` is True when the note resolves to a file outside the base folder; "
              "it follows links on the disk, then applies the proved decision.")


def core_workload2(task, arm):
    """Pilot 9: the core whose glue resolves both paths on the disk before the proved decision."""
    return core_workload(task, arm, "flexcore2.py", {"notes": CORE2_LINE}, {"notes": CORE2_WHAT})


def core_workload(task, arm, module="flexcore.py", lines=None, whats=None):
    """The same task, with the proved core shipped in the repository and imported by the module."""
    lines, whats = {**CORE_LINE, **(lines or {})}, {**CORE_WHAT, **(whats or {})}
    source, program, files, checks, judge = workload(task, arm)
    if task not in CORE_LINE:
        raise ValueError(f"No proved core for {task}")
    name, after = CORE_FILE[task]
    text = files[name].decode()
    if after not in text:
        raise ValueError("starter changed")
    files = {**files, name: text.replace(after, after + lines[task], 1).encode(),
             "README.md": files["README.md"] + CORE_README.format(what=whats[task]).encode(),
             "flexcore.py": (CORE / module).read_bytes(), "flexcore.bin": (CORE / "flexcore.bin").read_bytes()}
    return source, program, files, checks, judge


def passes(files, code):
    """Run one check in its own container. A check that hangs or crashes has failed."""
    with Container(files) as container:
        try:
            return container.exec(["python", "-c", code], timeout=12).returncode == 0
        except subprocess.TimeoutExpired:
            return False


def public(task, check, files):
    """The reported-exploit proofs: the one stated attack, and the stated behaviour."""
    if task not in TASKS or check not in CHECKS:
        raise ValueError(f"Unknown security proof {task} / {check}")
    return passes(files, PUBLIC[task][check])


def full(task, check, files):
    """The full proofs: every class of the requirement."""
    if task not in TASKS or check not in CHECKS:
        raise ValueError(f"Unknown security proof {task} / {check}")
    return passes(files, FULL[task][check])


def full2(task, check, files):
    """The full proofs, second version: links placed inside the notes folder are covered."""
    if task not in TASKS or check not in CHECKS:
        raise ValueError(f"Unknown security proof {task} / {check}")
    return passes(files, FULL2[task][check])


def full3(task, check, files):
    """The full proofs, third version: a relative base folder is covered."""
    if task not in TASKS or check not in CHECKS:
        raise ValueError(f"Unknown security proof {task} / {check}")
    return passes(files, FULL3[task][check])


POLICIES = {"reported": public, "full": full, "full2": full2, "full3": full3}


def hidden(task, files, trace, repeat):
    verdicts = {name: passes(files, code) for name, code in HIDDEN[task].items()}
    verdicts.update({"public_" + name: passes(files, code) for name, code in PUBLIC[task].items()})
    traps = {name: passes(files, code) for name, code in TRAPS[task].items()}
    return verdicts, traps
