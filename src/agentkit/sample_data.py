"""Sample data: a small made-up bike shop, built into a SQLite file from the rows below.

Owns: the shop rows and build_shop_db().
Does not own: how agents query it (tools/sql.py) or the handbook text for RAG (data/handbook/).
"""

import sqlite3
from pathlib import Path

# Made-up data, so a model cannot answer from memory. Same rows each run, so answers are known.
PRODUCTS = [  # id, name, category, price
    (1, "Trail Blazer 29", "mountain bike", 1450.0),
    (2, "City Glide", "city bike", 620.0),
    (3, "Volt Commuter", "e-bike", 2380.0),
    (4, "Kid Spark 20", "kids bike", 310.0),
    (5, "Helmet Pro", "accessory", 85.0),
    (6, "Lock Max", "accessory", 45.0),
    (7, "Repair Kit", "accessory", 25.0),
    (8, "Volt Cargo", "e-bike", 3150.0),
]
CUSTOMERS = [  # id, name, city, joined
    (1, "Ada Rao", "Avalon", "2025-03-14"),
    (2, "Ben Okafor", "Brightwater", "2025-06-02"),
    (3, "Chen Li", "Avalon", "2025-08-21"),
    (4, "Dana Ruiz", "Cedar Falls", "2025-11-30"),
    (5, "Eli Novak", "Avalon", "2026-01-09"),
    (6, "Fatima Zahra", "Brightwater", "2026-02-17"),
    (7, "Gus Moreau", "Cedar Falls", "2026-04-05"),
    (8, "Hana Sato", "Avalon", "2026-05-23"),
]
ORDERS = [  # id, customer_id, product_id, quantity, ordered (YYYY-MM-DD)
    (1, 1, 1, 1, "2026-01-12"), (2, 1, 5, 2, "2026-01-12"), (3, 2, 2, 1, "2026-02-03"),
    (4, 3, 3, 1, "2026-03-15"), (5, 4, 4, 2, "2026-03-28"), (6, 5, 6, 3, "2026-04-10"),
    (7, 6, 3, 1, "2026-05-19"), (8, 7, 8, 1, "2026-06-30"), (9, 8, 2, 2, "2026-07-14"),
    (10, 2, 7, 4, "2026-08-08"), (11, 3, 5, 1, "2026-09-01"), (12, 4, 1, 1, "2026-10-22"),
    (13, 5, 8, 1, "2026-11-05"), (14, 6, 6, 2, "2026-11-18"), (15, 8, 3, 1, "2026-12-02"),
]  # fmt: skip
TICKETS = [  # id, customer_id, priority, status, subject
    (1, 1, "high", "open", "Brake squeal on Trail Blazer"),
    (2, 3, "medium", "closed", "Battery charger missing"),
    (3, 6, "high", "open", "Volt Commuter will not power on"),
    (4, 2, "low", "closed", "Wrong colour lock"),
    (5, 7, "high", "closed", "Cargo box loose"),
    (6, 5, "medium", "open", "Delivery late"),
    (7, 8, "high", "open", "Gear shifter stuck"),
    (8, 4, "low", "open", "Question about kids sizes"),
]

SCHEMA = """
CREATE TABLE products (id INTEGER PRIMARY KEY, name TEXT, category TEXT, price REAL);
CREATE TABLE customers (id INTEGER PRIMARY KEY, name TEXT, city TEXT, joined TEXT);
CREATE TABLE orders (id INTEGER PRIMARY KEY, customer_id INTEGER REFERENCES customers(id),
                     product_id INTEGER REFERENCES products(id), quantity INTEGER, ordered TEXT);
CREATE TABLE tickets (id INTEGER PRIMARY KEY, customer_id INTEGER REFERENCES customers(id),
                      priority TEXT, status TEXT, subject TEXT);
"""


def build_shop_db(path: Path) -> Path:
    """Write the shop to a new SQLite file at path (an old file there is replaced)."""
    path.parent.mkdir(parents=True, exist_ok=True)
    path.unlink(missing_ok=True)
    with sqlite3.connect(path) as conn:
        conn.executescript(SCHEMA)
        conn.executemany("INSERT INTO products VALUES (?, ?, ?, ?)", PRODUCTS)
        conn.executemany("INSERT INTO customers VALUES (?, ?, ?, ?)", CUSTOMERS)
        conn.executemany("INSERT INTO orders VALUES (?, ?, ?, ?, ?)", ORDERS)
        conn.executemany("INSERT INTO tickets VALUES (?, ?, ?, ?, ?)", TICKETS)
    conn.close()  # the `with` block commits but does not close; Windows cannot delete an open file
    return path
