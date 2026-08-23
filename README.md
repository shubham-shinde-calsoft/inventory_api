# Inventory API

A Flask + SQLite API that returns inventory purchase records (with their details) between two dates.

Built with a layered architecture:

```
Controller (Flask route) -> Service (business logic) -> Repository (SQL) -> SQLite DB
```

## Project structure

```
inventory_api/
├── app.py             # Flask app: models, repository, service, controller
├── init_db.py          # Creates inventory.db and seeds sample data
├── requirements.txt    # Python dependencies
└── README.md
```

## Database schema

**Inventory**
| column       | type    | notes            |
|--------------|---------|------------------|
| id           | INTEGER | primary key      |
| purchase_dt  | TEXT    | format YYYY-MM-DD|
| cost         | REAL    |                  |

**InventoryDetails**
| column             | type    | notes                        |
|--------------------|---------|-------------------------------|
| id                 | INTEGER | primary key                   |
| inventory_id       | INTEGER | foreign key -> Inventory.id   |
| inventory_details  | TEXT    | free-text detail/note         |

## Setup

Requires Python 3.9+. No SQL server needed — SQLite is a single file, created automatically.

1. **Install dependencies**

   ```bash
   pip install -r requirements.txt
   ```

2. **Create and seed the database**

   ```bash
   python init_db.py
   ```

   This creates `inventory.db` in the project folder with 60 sample inventory records (dated throughout 2025), each linked to 1–3 detail entries. If `inventory.db` already has data, this step is skipped automatically — delete the file first if you want to reseed.

3. **Start the API**

   ```bash
   python app.py
   ```

   You should see:

   ```
   * Running on http://127.0.0.1:5000
   ```

   Leave this running in its own terminal.

## Using the API

### Get inventory details between two dates

```
GET /v1/inventory/details?start_date=YYYY-MM-DD&end_date=YYYY-MM-DD
```

Both `start_date` and `end_date` are required, in `YYYY-MM-DD` format.

**Example request (curl):**

```bash
curl.exe "http://127.0.0.1:5000/v1/inventory/details?start_date=2025-04-01&end_date=2025-04-30"
```

**Example request (browser):**

```
http://127.0.0.1:5000/v1/inventory/details?start_date=2025-04-01&end_date=2025-04-30
```

**Example response:**

```json
{
  "start_date": "2025-04-01",
  "end_date": "2025-04-30",
  "count": 2,
  "data": [
    {
      "inventory_id": 29,
      "purchase_dt": "2025-04-09",
      "cost": 2546.77,
      "details": [
        "Damaged goods replacement"
      ]
    },
    {
      "inventory_id": 22,
      "purchase_dt": "2025-04-16",
      "cost": 3739.13,
      "details": [
        "Damaged goods replacement",
        "Restock order, Warehouse 2"
      ]
    }
  ]
}
```

Each object in `data` is one inventory purchase. Its `details` array holds every related `InventoryDetails` row for that purchase — an item with three detail rows shows three strings, an item with none shows an empty list.

### Health check

```
GET /
```

Returns a simple status message and usage hint. Useful to confirm the server is up:

```bash
curl "http://127.0.0.1:5000/"
```

## Error handling

| Condition                          | Status | Example response                                                             |
|-------------------------------------|--------|--------------------------------------------------------------------------------|
| Missing `start_date` or `end_date`  | 400    | `{"error": "Both 'start_date' and 'end_date' are required (YYYY-MM-DD)."}`     |
| Invalid date format                 | 400    | `{"error": "Dates must be in YYYY-MM-DD format."}`                             |
| `start_date` after `end_date`       | 400    | `{"error": "'start_date' must be before or equal to 'end_date'.'"}`            |

**Example (bad format):**

```bash
curl.exe "http://127.0.0.1:5000/v1/inventory/details?start_date=2025-13-01&end_date=2025-06-30"
```

```json
{
  "error": "Dates must be in YYYY-MM-DD format."
}
```

## Notes

- This runs Flask's built-in development server (`app.run(debug=True)`) — fine for local testing, not for production. For production, run behind a WSGI server such as Gunicorn.
- The whole "database" is the `inventory.db` file sitting next to your scripts. Delete it and re-run `init_db.py` to reset the sample data.
- To point this at real inventory data instead of the generated sample set, replace the seeding logic in `init_db.py` with an import from your actual source (CSV, Excel, another database, etc.) — the API layer (`app.py`) doesn't need to change.
