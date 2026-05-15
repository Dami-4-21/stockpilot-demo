# Gestion des Stock

Professional single-site inventory management built with Flask and SQLite.

## Features

- Secure session-based authentication
- Role-based access control: `Admin`, `Manager`, `Employee`
- Traceable stock movements: `IN`, `OUT`, `ADJUSTMENT`
- Negative stock prevention
- Duplicate submission protection for movements
- Soft-archived products and users
- Audit logging for important actions
- Professional dashboard with inventory, products, movements, and users

## Getting Started

1. Create a virtual environment

```bash
python3 -m venv .venv
source .venv/bin/activate
```

2. Install dependencies

```bash
pip install -r requirements.txt
```

3. Configure environment variables

```bash
cp .env.example .env
```

At minimum, set:

- `SECRET_KEY`
- `INITIAL_ADMIN_EMAIL`
- `INITIAL_ADMIN_PASSWORD`

4. Run the application

```bash
python run.py
```

5. Open the platform

```text
http://localhost:5000
```

## Default Database

The app uses SQLite by default and stores the runtime database in:

```text
instance/inventory.sqlite3
```

## Demo Notes

- The database is initialized automatically on first boot.
- If no admin exists, the app will create one from `INITIAL_ADMIN_EMAIL` and `INITIAL_ADMIN_PASSWORD`.
- Categories are pre-seeded for a smoother first demo.
