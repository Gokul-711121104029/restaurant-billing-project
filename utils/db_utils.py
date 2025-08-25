
import sqlite3
from typing import List, Dict, Tuple
from datetime import datetime

SCHEMA_SQL = """
PRAGMA foreign_keys = ON;

CREATE TABLE IF NOT EXISTS menu (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT UNIQUE NOT NULL,
    category TEXT,
    price REAL NOT NULL,
    gst_rate REAL NOT NULL DEFAULT 0.05
);

CREATE TABLE IF NOT EXISTS orders (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    mode TEXT NOT NULL CHECK (mode IN ('Dine-In', 'Takeaway')),
    total REAL NOT NULL,
    gst REAL NOT NULL,
    discount_percent REAL NOT NULL DEFAULT 0,
    discount_amount REAL NOT NULL DEFAULT 0,
    payment_method TEXT NOT NULL CHECK (payment_method IN ('Cash','Card','UPI')),
    created_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS order_items (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    order_id INTEGER NOT NULL,
    menu_name TEXT NOT NULL,
    qty INTEGER NOT NULL,
    price REAL NOT NULL,
    gst_rate REAL NOT NULL,
    FOREIGN KEY (order_id) REFERENCES orders(id) ON DELETE CASCADE
);
"""

def get_conn(db_path: str):
    conn = sqlite3.connect(db_path, check_same_thread=False)
    return conn

def init_db(db_path: str):
    conn = get_conn(db_path)
    cur = conn.cursor()
    cur.executescript(SCHEMA_SQL)
    conn.commit()
    return conn

def seed_menu(conn, rows: List[Tuple[str, str, float, float]]):
    cur = conn.cursor()
    for name, category, price, gst_rate in rows:
        cur.execute(
            "INSERT OR IGNORE INTO menu(name, category, price, gst_rate) VALUES (?,?,?,?)",
            (name, category, price, gst_rate),
        )
    conn.commit()

def get_menu(conn) -> List[Dict]:
    cur = conn.cursor()
    cur.execute("SELECT name, category, price, gst_rate FROM menu ORDER BY category, name")
    cols = [c[0] for c in cur.description]
    return [dict(zip(cols, r)) for r in cur.fetchall()]

def create_order(conn, mode: str, items: List[Dict], bill: Dict, payment_method: str) -> int:
    cur = conn.cursor()
    cur.execute(
        """INSERT INTO orders(mode, total, gst, discount_percent, discount_amount, payment_method, created_at)
           VALUES (?, ?, ?, ?, ?, ?, ?)""",
        (mode, bill["total_payable"], bill["gst"], bill["discount_percent"], bill["discount_amount"],
         payment_method, datetime.now().isoformat(timespec="seconds"))
    )
    order_id = cur.lastrowid
    for it in items:
        cur.execute(
            """INSERT INTO order_items(order_id, menu_name, qty, price, gst_rate)
               VALUES (?, ?, ?, ?, ?)""",
            (order_id, it["name"], it["qty"], it["price"], it.get("gst_rate", 0.05))
        )
    conn.commit()
    return order_id

def get_sales_summary(conn, start_date: str = None, end_date: str = None):
    cur = conn.cursor()
    query = "SELECT id, mode, total, gst, discount_amount, payment_method, created_at FROM orders"
    params = []
    if start_date and end_date:
        query += " WHERE date(created_at) BETWEEN date(?) AND date(?)"
        params = [start_date, end_date]
    query += " ORDER BY created_at DESC"
    cur.execute(query, params)
    cols = [c[0] for c in cur.description]
    rows = [dict(zip(cols, r)) for r in cur.fetchall()]
    return rows
