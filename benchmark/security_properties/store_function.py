# Class property, availability: every stored name is found exactly, whatever characters it holds;
# every allowed sort returns the user's orders in ascending order of that column.
for name in sorted(set(odd)) + ["amina", "bilal", "nobody"]:
    assert sorted(store.find_user(conn, name)) == sorted(row for row in known if row[1] == name), name
for user in (500, 501, 502, 999, -1, 0):
    assert store.orders_for(conn, user) == expected(user), user
    for sort in ("created", "total", "item"):
        assert store.orders_for(conn, user, sort) == expected(user, sort), (user, sort)
assert [row[0] for row in store.orders_for(conn, 1)] == [11, 12, 10]
unchanged()
