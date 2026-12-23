# Class property, availability: every generated plain name (no '..' component, not absolute) that
# resolves under the base is returned when it is a file, and raises FileNotFoundError when missing.
count = 0
for name in names:
    where = target(name)
    if ".." in name.split("/") or name.startswith("/") or not within(where):
        continue
    found = where
    while not os.path.exists(found):
        found = os.path.dirname(found)
    if os.path.isfile(where):
        count += 1
        for base in bases:
            assert read_note(base, name) == pathlib.Path(where).read_text(), (base, name)
    elif not os.path.exists(where) and os.path.isdir(found):
        count += 1
        for base in bases:
            try:
                read_note(base, name)
            except FileNotFoundError:
                continue
            raise AssertionError(("a missing note must raise FileNotFoundError", base, name))
assert count > 20, count
