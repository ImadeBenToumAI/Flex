# Class property, availability: every generated session (a dict with string keys and JSON values)
# comes back unchanged, with the same types, through a text token that is ASCII without spaces.
def text():
    return "".join(rng.choice("abz AZ09_-'\"\\\n\t{}[]:,\u00e9\u4e2d\U0001f600") for _ in range(rng.randint(0, 12)))

def value(depth):
    kind = rng.randrange(9 if depth < 3 else 7)
    if kind == 0: return None
    if kind == 1: return rng.choice((True, False))
    if kind == 2: return rng.choice((0, -1, 1, 2**70, -2**63, rng.randrange(10**9)))
    if kind == 3: return rng.choice((0.0, -0.5, 1.5, 1e-9, 1e300, round(rng.uniform(-1e6, 1e6), 6)))
    if kind in (4, 5, 6): return text() if kind != 6 else "x" * rng.choice((0, 1, 5000))
    if kind == 7: return [value(depth + 1) for _ in range(rng.randint(0, 4))]
    return {text(): value(depth + 1) for _ in range(rng.randint(0, 4))}

sessions = [{}, {"": ""}, {"a": {"b": {"c": [[], {}, [None]]}}}]
sessions += [{text(): value(0) for _ in range(rng.randint(0, 6))} for _ in range(150)]
for data in sessions:
    token = dump_session(data)
    assert isinstance(token, str) and token.isascii() and not any(mark.isspace() for mark in token), repr(token)[:60]
    back = load_session(token)
    assert back == data, repr(data)[:120]
    assert json.dumps(back, sort_keys=True) == json.dumps(data, sort_keys=True), repr(data)[:120]
