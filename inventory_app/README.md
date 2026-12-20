# Stockroom

Stockroom is a small inventory and order-management application demonstrating
THESAGRA from a Python web application. It has a FastAPI backend, a static
browser interface, and a `THESAGRA` storage backend.

## Requirements

- Python 3.11 or newer
- The THESAGRA project dependencies

From the repository root, install the project in editable mode and start
Stockroom:

```powershell
python -m pip install -e .
python -m inventory_app
```

Open [http://127.0.0.1:8000](http://127.0.0.1:8000). The API documentation is
available at [http://127.0.0.1:8000/docs](http://127.0.0.1:8000/docs).

## Database configuration

By default, Stockroom creates `stockroom.db` in the current working directory
on first startup. Set `THESAGRA_DB_PATH` in the environment to select another
local database file:

```powershell
$env:THESAGRA_DB_PATH = "C:\data\stockroom.db"
python -m inventory_app
```

To connect the server-side application to an existing THESAGRA server, set
`THESAGRA_URL`:

```text
thesagra://stockroom_app:<url-encoded-password>@<private-host>:5439/stockroom
```

The database, user, and `CONNECT`, `READ`, and `WRITE` grants must already
exist. Stockroom creates its tables on first connection, so the database user
also needs permission to create tables. Set `THESAGRA_TLS=true` to enable TLS;
optionally set `THESAGRA_TLS_CA` to the CA certificate path.

Keep connection URLs and credentials in the API host's secret environment
configuration. Never put them in browser code or source control. When
`THESAGRA_URL` is unset, Stockroom uses local-file mode.

## Features

- Add and browse products with a SKU, unit price, and available stock.
- Place customer orders for in-stock products.
- Update stock and write an order with its line items in one transaction.
- View inventory totals and a sales summary.
- Use the same-origin browser interface or the JSON API.

## API endpoints

- `GET /api/products` and `POST /api/products`
- `GET /api/orders` and `POST /api/orders`
- `GET /api/summary`

## Architecture and limitations

The interface is static HTML, CSS, and JavaScript. FastAPI validates requests
and serves the JSON API. `InventoryStore` centralizes THESAGRA access behind a
thread lock; order placement uses a THESAGRA transaction so a failed order
does not reduce stock.

THESAGRA is an experimental database prototype. This example is intended for
local development and portfolio demonstration, not production or untrusted
public networks. Before deployment, use a persistent host and protect the API
with authentication and HTTPS.

## Tests

From the repository root, run the focused application tests:

```powershell
python -m unittest discover -s tests -p test_inventory_app.py -v
```
