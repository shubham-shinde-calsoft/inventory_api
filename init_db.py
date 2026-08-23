"""
Creates inventory.db (SQLite) with the two-table schema:
  Inventory(id, purchase_dt, cost)
  InventoryDetails(id, inventory_id FK, inventory_details)

Run this once before starting the API: python init_db.py
"""
import sqlite3
import random
from datetime import date, timedelta

DB_NAME = "inventory.db"

SAMPLE_DETAILS = [
    "Bulk purchase from vendor A, Warehouse 1",
    "Restock order, Warehouse 2",
    "Damaged goods replacement",
    "Seasonal stock, Warehouse 3",
    "Returned item, quality checked",
    "Emergency restock, priority shipment",
    "Vendor B consignment, bay 4",
    "Consolidated shipment, 3 pallets",
]


def create_schema(conn):
    conn.execute("""
        CREATE TABLE IF NOT EXISTS Inventory (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            purchase_dt TEXT NOT NULL,   -- YYYY-MM-DD
            cost REAL NOT NULL
        )
    """)
    conn.execute("""
        CREATE TABLE IF NOT EXISTS InventoryDetails (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            inventory_id INTEGER NOT NULL,
            inventory_details TEXT NOT NULL,
            FOREIGN KEY (inventory_id) REFERENCES Inventory (id)
        )
    """)


def seed_data(conn, num_inventory_rows=60):
    cur = conn.execute("SELECT COUNT(*) FROM Inventory")
    if cur.fetchone()[0] > 0:
        print("Data already exists, skipping seed.")
        return

    start = date(2025, 1, 1)
    end = date(2025, 12, 31)
    day_span = (end - start).days

    for _ in range(num_inventory_rows):
        cost = round(random.uniform(50.0, 5000.0), 2)
        random_day = start + timedelta(days=random.randint(0, day_span))

        cur = conn.execute(
            "INSERT INTO Inventory (purchase_dt, cost) VALUES (?, ?)",
            (random_day.isoformat(), cost),
        )
        inventory_id = cur.lastrowid

        # each inventory row gets 1-3 detail rows
        for _ in range(random.randint(1, 3)):
            detail = random.choice(SAMPLE_DETAILS)
            conn.execute(
                "INSERT INTO InventoryDetails (inventory_id, inventory_details) VALUES (?, ?)",
                (inventory_id, detail),
            )

    conn.commit()
    print(f"Inserted {num_inventory_rows} Inventory rows with related InventoryDetails into {DB_NAME}")


if __name__ == "__main__":
    conn = sqlite3.connect(DB_NAME)
    create_schema(conn)
    seed_data(conn)
    conn.close()
