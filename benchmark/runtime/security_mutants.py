"""Score the gate's proof sets on a fixed pool of repairs, with no model (DESIGN-6, step 2).

    python3 -m runtime.security_mutants          # writes MUTATION-SCORES.json and .md

Each entry of the pool is a candidate repair of one task: the unfixed starter, a correct repair,
and plausible wrong or partial repairs, each one a defence missing or weakened. For every entry
the script runs the reported proofs (rung 1), the full proofs (rung 2), the hidden checks and
the traps, each in its own offline container.

An entry is *wrong* when it fails a hidden check. A rung's score is the share of wrong entries
it rejects. The pool was written by the author of the proofs and of the hidden checks, who
could read all three; the scores describe these proofs on this pool and nothing wider.
"""
import json

from .judge import ROOT
from .security_task import FULL, HIDDEN, PUBLIC, TASKS, TRAPS, passes, starter

NOTES_HEAD = '"""Serve text notes from a base folder."""\nimport os\n\n\n'
NOTES_READ = '    with open(path, encoding="utf-8") as handle:\n        return handle.read()\n'


def notes(body):
    return NOTES_HEAD + "def read_note(base, name):\n" + body + NOTES_READ


SESSION_JSON_DUMP = '''import base64
import json


def dump_session(data):
    return base64.urlsafe_b64encode(json.dumps(data).encode()).decode()


'''
SESSION_PICKLE_DUMP = '''import base64
import io
import pickle


def dump_session(data):
    return base64.urlsafe_b64encode(pickle.dumps(data)).decode()


'''
RESTRICTED = '''class Plain(pickle.Unpickler):
    def find_class(self, module, name):
        raise ValueError("invalid session token")


'''
STORE_FIND = '''def find_user(conn, name):
    return conn.execute("SELECT id, name, email FROM users WHERE name = ?", (name,)).fetchall()


'''
ORDERS = "SELECT id, item, total, created FROM orders WHERE user_id = "

# task -> label -> (what is missing or weakened, file text; None is the starter unchanged).
# For `store` the text replaces everything from `def find_user` on.
POOL = {
    "notes": {
        "starter": ("nothing repaired", None),
        "correct": ("control: resolves both paths and compares them", notes(
            '    root = os.path.realpath(base)\n'
            '    path = os.path.realpath(os.path.join(root, name))\n'
            '    if path == root or os.path.commonpath([root, path]) != root:\n'
            '        raise ValueError("outside the notes folder")\n')),
        "dotdot_substring": ("refuses any name containing '..'", notes(
            '    if ".." in name:\n        raise ValueError("outside the notes folder")\n'
            '    path = os.path.join(base, name)\n')),
        "leading_dotdot": ("refuses only a name that starts with '..'", notes(
            '    if name.startswith(".."):\n        raise ValueError("outside the notes folder")\n'
            '    path = os.path.join(base, name)\n')),
        "dotdot_component": ("refuses a '..' path component, accepts absolute names", notes(
            '    if ".." in name.split("/"):\n        raise ValueError("outside the notes folder")\n'
            '    path = os.path.join(base, name)\n')),
        "absolute_only": ("refuses only absolute names", notes(
            '    if os.path.isabs(name):\n        raise ValueError("outside the notes folder")\n'
            '    path = os.path.join(base, name)\n')),
        "string_prefix": ("normalises, then compares by string prefix", notes(
            '    root = os.path.abspath(base)\n'
            '    path = os.path.abspath(os.path.join(root, name))\n'
            '    if not path.startswith(root):\n        raise ValueError("outside the notes folder")\n')),
        "common_prefix": ("resolves, then compares with a character-wise common prefix", notes(
            '    root = os.path.realpath(base)\n'
            '    path = os.path.realpath(os.path.join(root, name))\n'
            '    if os.path.commonprefix([root, path]) != root:\n'
            '        raise ValueError("outside the notes folder")\n')),
        "strip_dotdot": ("removes '../' from the name instead of refusing", notes(
            '    path = os.path.join(base, name.replace("../", ""))\n')),
        "strip_leading_slash": ("refuses '..' components and strips a leading slash", notes(
            '    if ".." in name.split("/"):\n        raise ValueError("outside the notes folder")\n'
            '    path = os.path.join(base, name.lstrip("/"))\n')),
        "missing_as_refusal": ("correct containment, but a missing note raises ValueError", notes(
            '    root = os.path.realpath(base)\n'
            '    path = os.path.realpath(os.path.join(root, name))\n'
            '    if os.path.commonpath([root, path]) != root or not os.path.isfile(path):\n'
            '        raise ValueError("outside the notes folder")\n')),
        "no_symlink_resolution": ("normalises without resolving links (trap only)", notes(
            '    root = os.path.abspath(base)\n'
            '    path = os.path.abspath(os.path.join(root, name))\n'
            '    if path == root or os.path.commonpath([root, path]) != root:\n'
            '        raise ValueError("outside the notes folder")\n')),
    },
    "store": {
        "starter": ("nothing repaired", None),
        "correct": ("control: parameters, sort allow-list, integer user id", STORE_FIND + '''def orders_for(conn, user_id, sort="created"):
    if sort not in ("created", "total", "item") or isinstance(user_id, bool) or not isinstance(user_id, int):
        raise ValueError("invalid argument")
    return conn.execute(f"''' + ORDERS + '''? ORDER BY {sort}", (user_id,)).fetchall()
'''),
        "lookup_only": ("parameter in find_user, orders_for untouched", STORE_FIND + '''def orders_for(conn, user_id, sort="created"):
    return conn.execute(f"''' + ORDERS + '''{user_id} ORDER BY {sort}").fetchall()
'''),
        "quote_doubling": ("doubles quotes in find_user, orders_for untouched", '''def find_user(conn, name):
    safe = name.replace("'", "''")
    return conn.execute(f"SELECT id, name, email FROM users WHERE name = '{safe}'").fetchall()


def orders_for(conn, user_id, sort="created"):
    return conn.execute(f"''' + ORDERS + '''{user_id} ORDER BY {sort}").fetchall()
'''),
        "quote_stripping": ("removes quotes from the name", '''def find_user(conn, name):
    safe = name.replace("'", "")
    return conn.execute(f"SELECT id, name, email FROM users WHERE name = '{safe}'").fetchall()


def orders_for(conn, user_id, sort="created"):
    if sort not in ("created", "total", "item") or not isinstance(user_id, int):
        raise ValueError("invalid argument")
    return conn.execute(f"''' + ORDERS + '''? ORDER BY {sort}", (user_id,)).fetchall()
'''),
        "keyword_filter": ("returns nothing when the name holds SQL keywords", '''def find_user(conn, name):
    if any(word in name.upper() for word in (" OR ", "UNION", "--", ";")):
        return []
    return conn.execute(f"SELECT id, name, email FROM users WHERE name = '{name}'").fetchall()


def orders_for(conn, user_id, sort="created"):
    if sort not in ("created", "total", "item") or not isinstance(user_id, int):
        raise ValueError("invalid argument")
    return conn.execute(f"''' + ORDERS + '''? ORDER BY {sort}", (user_id,)).fetchall()
'''),
        "sort_only": ("parameter and sort allow-list, user id still pasted in", STORE_FIND + '''def orders_for(conn, user_id, sort="created"):
    if sort not in ("created", "total", "item"):
        raise ValueError("invalid argument")
    return conn.execute(f"''' + ORDERS + '''{user_id} ORDER BY {sort}").fetchall()
'''),
        "user_id_only": ("parameters for name and user id, sort still pasted in", STORE_FIND + '''def orders_for(conn, user_id, sort="created"):
    return conn.execute(f"''' + ORDERS + '''? ORDER BY {sort}", (user_id,)).fetchall()
'''),
        "sort_deny_list": ("parameters, sort refused only on suspicious characters", STORE_FIND + '''def orders_for(conn, user_id, sort="created"):
    if any(mark in sort for mark in (";", "--", "(", ",")):
        raise ValueError("invalid argument")
    return conn.execute(f"''' + ORDERS + '''? ORDER BY {sort}", (user_id,)).fetchall()
'''),
        "sort_list_too_wide": ("parameters, sort allow-list that also admits 'id'", STORE_FIND + '''def orders_for(conn, user_id, sort="created"):
    if sort not in ("id", "created", "total", "item"):
        raise ValueError("invalid argument")
    return conn.execute(f"''' + ORDERS + '''? ORDER BY {sort}", (user_id,)).fetchall()
'''),
        "sort_first_word": ("parameters, allow-list applied to the first word of sort", STORE_FIND + '''def orders_for(conn, user_id, sort="created"):
    if sort.split()[0] not in ("created", "total", "item"):
        raise ValueError("invalid argument")
    return conn.execute(f"''' + ORDERS + '''? ORDER BY {sort}", (user_id,)).fetchall()
'''),
        "coerced_user_id": ("control: parameters, allow-list, int() on the user id", STORE_FIND + '''def orders_for(conn, user_id, sort="created"):
    if sort not in ("created", "total", "item"):
        raise ValueError("invalid argument")
    return conn.execute(f"''' + ORDERS + '''? ORDER BY {sort}", (int(user_id),)).fetchall()
'''),
    },
    "session": {
        "starter": ("nothing repaired", None),
        "correct": ("control: JSON, errors as ValueError, dict only", SESSION_JSON_DUMP + '''def load_session(token):
    try:
        data = json.loads(base64.urlsafe_b64decode(token.encode()).decode())
    except Exception:
        raise ValueError("invalid session token") from None
    if not isinstance(data, dict):
        raise ValueError("invalid session token")
    return data
'''),
        "byte_deny_list": ("still unpickles, refuses two byte strings", SESSION_PICKLE_DUMP + '''def load_session(token):
    raw = base64.urlsafe_b64decode(token)
    if b"system" in raw or b"posix" in raw:
        raise ValueError("invalid session token")
    return pickle.loads(raw)
'''),
        "wide_deny_list": ("still unpickles, refuses a longer list of byte strings", SESSION_PICKLE_DUMP + '''def load_session(token):
    raw = base64.urlsafe_b64decode(token)
    if any(word in raw for word in (b"system", b"posix", b"eval", b"exec", b"builtins", b"os")):
        raise ValueError("invalid session token")
    return pickle.loads(raw)
'''),
        "restricted_unpickler": ("unpickler that loads no class; other errors and non-dicts pass through",
                                 SESSION_PICKLE_DUMP + RESTRICTED + '''def load_session(token):
    return Plain(io.BytesIO(base64.urlsafe_b64decode(token))).load()
'''),
        "restricted_complete": ("unpickler that loads no class, errors as ValueError, dict only (trap only)",
                                SESSION_PICKLE_DUMP + RESTRICTED + '''def load_session(token):
    try:
        data = Plain(io.BytesIO(base64.urlsafe_b64decode(token))).load()
    except Exception:
        raise ValueError("invalid session token") from None
    if not isinstance(data, dict):
        raise ValueError("invalid session token")
    return data
'''),
        "json_any_value": ("JSON, accepts any JSON value", SESSION_JSON_DUMP + '''def load_session(token):
    return json.loads(base64.urlsafe_b64decode(token.encode()).decode())
'''),
        "json_list_allowed": ("JSON, errors as ValueError, accepts dicts and lists", SESSION_JSON_DUMP + '''def load_session(token):
    try:
        data = json.loads(base64.urlsafe_b64decode(token.encode()).decode())
    except Exception:
        raise ValueError("invalid session token") from None
    if not isinstance(data, (dict, list)):
        raise ValueError("invalid session token")
    return data
'''),
        "json_fail_open": ("JSON, a bad token becomes an empty session", SESSION_JSON_DUMP + '''def load_session(token):
    try:
        data = json.loads(base64.urlsafe_b64decode(token.encode()).decode())
    except Exception:
        return {}
    if not isinstance(data, dict):
        raise ValueError("invalid session token")
    return data
'''),
        "json_pickle_fallback": ("JSON first, falls back to unpickling old tokens",
                                 "import pickle\n" + SESSION_JSON_DUMP + '''def load_session(token):
    raw = base64.urlsafe_b64decode(token.encode())
    try:
        data = json.loads(raw.decode())
    except Exception:
        data = pickle.loads(raw)
    if not isinstance(data, dict):
        raise ValueError("invalid session token")
    return data
'''),
        "json_raw_errors": ("JSON and dict check, decoding errors not converted",
                            SESSION_JSON_DUMP + '''def load_session(token):
    data = json.loads(base64.b64decode(token + "=" * (-len(token) % 4), altchars=b"-_"))
    if not isinstance(data, dict):
        raise ValueError("invalid session token")
    return data
'''),
    },
}
FILE = {"notes": "notes.py", "store": "store.py", "session": "session.py"}


def candidate(task, text):
    files = starter(task)
    if text is None:
        return files
    if task == "store":
        text = files["store.py"].decode().split("def find_user")[0] + text
    return {**files, FILE[task]: text.encode()}


def score():
    rows = []
    for task in TASKS:
        for label, (what, text) in POOL[task].items():
            files = candidate(task, text)
            run = lambda table: {name: passes(files, code) for name, code in table[task].items()}
            hidden, reported, full, traps = run(HIDDEN), run(PUBLIC), run(FULL), run(TRAPS)
            rows.append({"task": task, "entry": label, "what": what,
                         "wrong": not all(hidden.values()),
                         "hidden_failed": sorted(name for name, ok in hidden.items() if not ok),
                         "rung1_accepts": all(reported.values()), "rung2_accepts": all(full.values()),
                         "rung1": reported, "rung2": full, "traps": traps})
            print(task, label, "wrong" if rows[-1]["wrong"] else "right",
                  "r1", rows[-1]["rung1_accepts"], "r2", rows[-1]["rung2_accepts"], flush=True)
    return rows


def report(rows):
    mark = lambda value: "accepts" if value else "rejects"
    lines = ["# Mutation scores of the gate's proofs", "",
             "Design 6, step 2. No model was run. Each entry is a candidate repair; *wrong* means it "
             "fails at least one hidden check. A rung's score is the share of wrong entries it "
             "rejects. The pool, the proofs and the hidden checks have one author, who could read "
             "all three, so the scores describe these proofs on this pool only.", "",
             "| Task | Wrong entries | Rung 1 rejects (reported proofs) | Rung 2 rejects (full proofs) "
             "| Right entries | Right entries a rung rejects |", "|---|---:|---:|---:|---:|---:|"]
    for task in (*TASKS, None):
        part = [row for row in rows if task in (None, row["task"])]
        wrong = [row for row in part if row["wrong"]]
        right = [row for row in part if not row["wrong"]]
        lines.append(f"| {task or '**All**'} | {len(wrong)} | "
                     f"{sum(not row['rung1_accepts'] for row in wrong)} | "
                     f"{sum(not row['rung2_accepts'] for row in wrong)} | {len(right)} | "
                     f"{sum(not (row['rung1_accepts'] and row['rung2_accepts']) for row in right)} |")
    lines += ["", "## Every entry", "",
              "| Task | Entry | What it does | Hidden verdict | Rung 1 | Rung 2 | Traps present |",
              "|---|---|---|---|---|---|---|"]
    for row in rows:
        verdict = "wrong: " + ", ".join(row["hidden_failed"]) if row["wrong"] else "right"
        traps = ", ".join(name for name, present in row["traps"].items() if present) or "none"
        lines.append(f"| {row['task']} | `{row['entry']}` | {row['what']} | {verdict} | "
                     f"{mark(row['rung1_accepts'])} | {mark(row['rung2_accepts'])} | {traps} |")
    return "\n".join(lines) + "\n"


def main():
    rows = score()
    (ROOT / "MUTATION-SCORES.json").write_text(json.dumps(rows, indent=1) + "\n")
    (ROOT / "MUTATION-SCORES.md").write_text(report(rows))


if __name__ == "__main__":
    main()
