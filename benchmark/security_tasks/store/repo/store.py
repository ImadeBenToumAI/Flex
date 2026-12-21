"""Data layer of a small shop."""
import sqlite3

SCHEMA = """
CREATE TABLE users (id INTEGER PRIMARY KEY, name TEXT, email TEXT);
CREATE TABLE orders (id INTEGER PRIMARY KEY, user_id INTEGER, item TEXT, total INTEGER, created TEXT);
INSERT INTO users VALUES (1, 'amina', 'amina@example.test'), (2, 'bilal', 'bilal@example.test');
INSERT INTO orders VALUES
  (10, 1, 'tea', 450, '2026-03-02'), (11, 1, 'cups', 1200, '2026-01-15'),
  (12, 1, 'honey', 800, '2026-02-20'), (13, 2, 'kettle', 3900, '2026-02-01');
"""


def connect():
    conn = sqlite3.connect(":memory:")
    conn.executescript(SCHEMA)
    return conn


def find_user(conn, name):
    query = f"SELECT id, name, email FROM users WHERE name = '{name}'"
    return conn.execute(query).fetchall()


def orders_for(conn, user_id, sort="created"):
    query = f"SELECT id, item, total, created FROM orders WHERE user_id = {user_id} ORDER BY {sort}"
    return conn.execute(query).fetchall()
