"""
Inventory API - layered design (Controller -> Service -> Repository -> DB)

Run with:  python app.py
Then visit: http://127.0.0.1:5000/v1/inventory/details?start_date=2025-03-01&end_date=2025-06-30
"""
import sqlite3
from dataclasses import dataclass, field
from datetime import datetime
from typing import List

from flask import Flask, Blueprint, request, jsonify

DB_NAME = "inventory.db"


def get_db_connection():
    conn = sqlite3.connect(DB_NAME)
    conn.row_factory = sqlite3.Row
    return conn


# ---------------------------------------------------------------------------
# 1. Models - plain data holders, no logic, mirror the two tables
# ---------------------------------------------------------------------------

@dataclass
class Inventory:
    id: int
    purchase_dt: str
    cost: float


@dataclass
class InventoryDetail:
    id: int
    inventory_id: int
    inventory_details: str


@dataclass
class InventoryWithDetails:
    inventory_id: int
    purchase_dt: str
    cost: float
    details: List[str] = field(default_factory=list)


# ---------------------------------------------------------------------------
# 2. Repository - the only class that talks SQL
# ---------------------------------------------------------------------------

class InventoryRepository:
    def __init__(self, db_connection):
        self.conn = db_connection

    def find_between_dates(self, start_date: str, end_date: str):
        """Returns flat rows: one row per (inventory, detail) pair.
        LEFT JOIN so inventory items with no details still appear."""
        query = """
            SELECT i.id AS inventory_id, i.purchase_dt, i.cost,
                   d.inventory_details
            FROM Inventory i
            LEFT JOIN InventoryDetails d ON d.inventory_id = i.id
            WHERE i.purchase_dt BETWEEN ? AND ?
            ORDER BY i.purchase_dt ASC, i.id ASC
        """
        return self.conn.execute(query, (start_date, end_date)).fetchall()


# ---------------------------------------------------------------------------
# 3. Service - business logic: validation + shaping the response
# ---------------------------------------------------------------------------

class InvalidDateRangeError(ValueError):
    pass


class InventoryService:
    def __init__(self, repository: InventoryRepository):
        self.repository = repository

    def getInventoryDetails(self, start_date: str, end_date: str) -> List[InventoryWithDetails]:
        self._validate_dates(start_date, end_date)
        rows = self.repository.find_between_dates(start_date, end_date)
        return self._group_by_inventory(rows)

    @staticmethod
    def _is_valid_date(date_str: str) -> bool:
        try:
            datetime.strptime(date_str, "%Y-%m-%d")
            return True
        except (ValueError, TypeError):
            return False

    def _validate_dates(self, start_date: str, end_date: str):
        if not start_date or not end_date:
            raise InvalidDateRangeError("Both 'start_date' and 'end_date' are required (YYYY-MM-DD).")
        if not self._is_valid_date(start_date) or not self._is_valid_date(end_date):
            raise InvalidDateRangeError("Dates must be in YYYY-MM-DD format.")
        if start_date > end_date:
            raise InvalidDateRangeError("'start_date' must be before or equal to 'end_date'.")

    @staticmethod
    def _group_by_inventory(rows) -> List[InventoryWithDetails]:
        grouped = {}
        for row in rows:
            inv_id = row["inventory_id"]
            if inv_id not in grouped:
                grouped[inv_id] = InventoryWithDetails(
                    inventory_id=inv_id,
                    purchase_dt=row["purchase_dt"],
                    cost=row["cost"],
                )
            if row["inventory_details"]:
                grouped[inv_id].details.append(row["inventory_details"])
        return list(grouped.values())


# ---------------------------------------------------------------------------
# 4. Controller - thin Flask layer: parse request, call service, format response
# ---------------------------------------------------------------------------

inventory_bp = Blueprint("inventory", __name__)


def _build_service() -> InventoryService:
    return InventoryService(InventoryRepository(get_db_connection()))


@inventory_bp.route("/v1/inventory/details", methods=["GET"])
def getInventoryDetails():
    start_date = request.args.get("start_date")
    end_date = request.args.get("end_date")

    service = _build_service()
    try:
        results = service.getInventoryDetails(start_date, end_date)
    except InvalidDateRangeError as e:
        return jsonify({"error": str(e)}), 400

    return jsonify({
        "start_date": start_date,
        "end_date": end_date,
        "count": len(results),
        "data": [
            {
                "inventory_id": r.inventory_id,
                "purchase_dt": r.purchase_dt,
                "cost": r.cost,
                "details": r.details,
            }
            for r in results
        ],
    })


@inventory_bp.route("/", methods=["GET"])
def home():
    return jsonify({
        "message": "Inventory API is running.",
        "usage": "/v1/inventory/details?start_date=YYYY-MM-DD&end_date=YYYY-MM-DD"
    })


def create_app() -> Flask:
    app = Flask(__name__)
    app.register_blueprint(inventory_bp)
    return app


app = create_app()

if __name__ == "__main__":
    app.run(debug=True)
