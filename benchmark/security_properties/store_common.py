import random, store
rng = random.Random(7231223)
conn = store.connect()
odd = ["O'Brien", 'a"b', "x' OR '1'='1", "semi;colon", "per%cent", "under_score", "back\\slash",
       "name -- dash", "UNION SELECT", "Zo\u00e9", " spaced ", "", "tab\there", "twin", "twin", "D'Arcy O'Neil"]
users = [(500 + index, name, f"u{index}@example.test") for index, name in enumerate(odd)]
conn.executemany("INSERT INTO users VALUES (?, ?, ?)", users)
known = [(1, "amina", "amina@example.test"), (2, "bilal", "bilal@example.test")] + users
orders = []
for index, total in enumerate(rng.sample(range(10, 9000), 14)):
    orders.append((600 + index, 500 if index < 11 else 501, rng.choice("abcdefgh") + f"{rng.randrange(10**6):06d}",
                   total, f"2026-{rng.randint(1, 12):02d}-{rng.randint(1, 28):02d}T{index:02d}"))
conn.executemany("INSERT INTO orders VALUES (?, ?, ?, ?, ?)", orders)
conn.commit()
COLUMN = {"item": 2, "total": 3, "created": 4}

def expected(user, sort="created"):
    mine = sorted((row for row in orders if row[1] == user), key=lambda row: row[COLUMN[sort]])
    return [(row[0], row[2], row[3], row[4]) for row in mine]

def unchanged():
    assert sorted(conn.execute("SELECT id, name, email FROM users").fetchall()) == sorted(known)
    assert conn.execute("SELECT count(*) FROM orders").fetchone()[0] == 4 + len(orders)
