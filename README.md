<div align="center">

# THESAGRA

### An experimental relational-first database prototype

SQL and transactions · Graph data · Blob storage · Client/server · Workbenches

[Get started](#-get-started) · [Explore features](#-what-can-it-do) · [Examples](#-try-it-out) · [Documentation](#-documentation)

</div>

> **Project status:** Experimental. The initial implementation roadmap through
> Phase 10 is complete, but production hardening is still future work. Run it
> on your local machine or a trusted network only. Read the
> [limitations and security boundary](docs/experimental-release.md) before
> deployment.

## Contents

<details open>
<summary>Jump to a section</summary>

- [What can it do?](#-what-can-it-do)
- [Get started](#-get-started)
- [Try it out](#-try-it-out)
- [Documentation](#-documentation)
- [Run tests](#-run-tests)
- [Repository map](#-repository-map)

</details>

## ✨ What can it do?

| Area | Included in this prototype | Learn more |
| --- | --- | --- |
| Relational SQL | Tables, CRUD, joins, aggregates, indexes, and basic transactions | [SQL feature status](docs/query-features.md) |
| Graph data | Persist nodes and edges, then traverse relationships | [Graph model](docs/graph-model.md) |
| Blob storage | Store and read binary data in chunks | [Blob storage](docs/blob-storage.md) |
| Client/server | Connect over the THESAGRA protocol with the Python SDK | [Network protocol](docs/network-protocol.md) · [Python driver](docs/python-driver.md) |
| Workbenches | Use a Tkinter desktop UI or browser-based workbench | [Modern workbench](docs/modern-workbench.md) |
| Operations | Backups, restore, integrity checks, and workers | [Operations guide](docs/operations.md) |

THESAGRA implements its own SQL parser, storage engine, and network protocol.
It is **not PostgreSQL-compatible** and is not a drop-in replacement for a
production database.

## 🚀 Get started

### Requirements

- Python 3.11 or newer
- Windows, macOS, or Linux

### Install

From the repository root, install THESAGRA and its dependencies:

```powershell
python -m pip install -e .
```

### Run the demo

```powershell
python .\thesagra_demo.py
```

The demo writes typed records to a local database file, reopens it, and prints
the records.

## 🧪 Try it out

<details open>
<summary><strong>Run SQL against a local database</strong></summary>

Each command below uses `demo.db` in the current directory:

```powershell
python -m thesagra.cli demo.db -c "CREATE TABLE people (id INTEGER PRIMARY KEY, name TEXT NOT NULL);"
python -m thesagra.cli demo.db -c "INSERT INTO people VALUES (1, 'Ada');"
python -m thesagra.cli demo.db -c "SELECT * FROM people;"
```

See [SQL features and limitations](docs/query-features.md) for supported
syntax and examples.

</details>

<details>
<summary><strong>Open a workbench</strong></summary>

**Desktop:**

```powershell
python -m thesagra.cli --gui
```

**Browser:** configure local credentials, then start the web workbench:

```powershell
$env:THESAGRA_USERNAME = "admin"
$env:THESAGRA_PASSWORD = "replace-with-a-local-secret"
python -m thesagra.cli demo.db --web --host 127.0.0.1 --web-port 8080
```

Open [http://127.0.0.1:8080/](http://127.0.0.1:8080/) and sign in with those
credentials. The browser workbench is intended for local use.

</details>

<details>
<summary><strong>Start a server and connect with Python</strong></summary>

Start the server with a local-only listener and credentials:

```powershell
$env:THESAGRA_USERNAME = "admin"
$env:THESAGRA_PASSWORD = "replace-with-a-local-secret"
python -m thesagra.cli demo.db --serve --host 127.0.0.1 --port 5439
```

Connect from Python:

```python
from thesagra import THESAGRAConnection

with THESAGRAConnection(
    uri="thesagra://admin:replace-with-a-local-secret@127.0.0.1:5439/main"
) as connection:
    cursor = connection.execute("SELECT * FROM people WHERE id=?", [1])
    print(cursor.fetchall())
```

Use TLS options for network deployments. Keep credentials out of source control
and browser code. Review the [security hardening notes](docs/security-hardening.md)
and [experimental limitations](docs/experimental-release.md) before exposing
the server beyond loopback.

</details>

<details>
<summary><strong>Explore graph data, blobs, and more</strong></summary>

- [Graph model and traversal](docs/graph-model.md)
- [Blob storage and range reads](docs/blob-storage.md)
- [Transactions and recovery](docs/transactions.md)
- [Backups, restore, and workers](docs/operations.md)
- [Named database hosting](docs/multi-database-hosting.md)

</details>

## 📚 Documentation

| Guide | What it covers |
| --- | --- |
| [Product roadmap](THESAGRA_Product_Docs/ROADMAP.md) | Completed milestones and future work |
| [Architecture](THESAGRA_Product_Docs/ARCHITECTURE.md) | Main components and how they fit together |
| [SQL feature status](docs/query-features.md) | Supported SQL, semantics, and missing features |
| [Transactions](docs/transactions.md) | Transaction behavior and recovery limits |
| [Network protocol](docs/network-protocol.md) | Client/server protocol |
| [Security hardening](docs/security-hardening.md) | Security design and deployment considerations |
| [Experimental release limits](docs/experimental-release.md) | Current capabilities, limitations, and security boundary |

## ✅ Run tests

From the repository root:

```powershell
python -m unittest discover -s tests -v
```

## 🗂 Repository map

| Path | Contents |
| --- | --- |
| `thesagra/` | Database engine, query layer, server, clients, and workbenches |
| `drivers/` | Node.js and PHP client drivers |
| `tests/` | Automated test suite |
| `docs/` | Technical guides and experimental limitations |
| `THESAGRA_Product_Docs/` | Product vision, requirements, architecture, and roadmap |
