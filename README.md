# Telegram Bonus Bot with Link-in-Bio Landing

This repository contains a full‑stack project that implements a bonus points system for a small retail
business.  Customers receive unique QR codes with their purchases; scanning the QR takes them to a
link‑in‑bio style landing page from which they can open a Telegram bot, browse a catalogue of goods,
or visit external marketplaces such as Vinted, OLX, TikTok or Instagram.  The Telegram bot
redeems codes, maintains a running points balance per customer and allows redemption of points for
rewards.  Administrators can import codes from CSV, inspect statistics and adjust balances or
reverse transactions.

## Features

* **Link‑in‑bio landing** – A FastAPI application that serves a simple web page at `/u?code=<CODE>`.
  The page displays buttons for opening the Telegram bot (deep‑linking with the code), for
  visiting external URLs and for browsing the catalogue.  It also shows the code in plain text in
  case the customer prefers manual entry.  A call‑to‑action encourages leaving a review on
  Instagram.

* **Telegram bot** – Built with [aiogram v3](https://docs.aiogram.dev/).  Supports `/start` with an optional code,
  `/balance`, `/catalog`, `/redeem`, `/help` and a suite of admin commands.  Codes are
  single‑use; balances are calculated from an append‑only `transactions` ledger.  Prizes are
  listed in a catalogue and can be redeemed via inline buttons.  Admin commands allow code
  refunds, manual adjustments, reward management and CSV imports.

* **Database** – PostgreSQL accessed asynchronously via SQLAlchemy 2.0.  Tables include `users`,
  `codes`, `transactions`, `rewards` and `redemptions`.  The `transactions` table stores both
  credit and debit entries for reliable balance computation and auditing.  Alembic migrations
  initialise the schema.

* **Code generation and import** – A standalone script `generate_codes.py` can generate batches of
  random codes, insert them into the database, export them as an Excel file and create QR images
  encoded with the correct landing URL.  Admins can later import CSV files of codes via bot
  command.

* **Dockerised deployment** – Dockerfiles for the bot and the web service plus a docker‑compose
  configuration make it easy to deploy the project in production.  Bash scripts handle local
  startup, migrations, backups and restores.

* **Tests** – A minimal test suite using pytest and pytest‑asyncio validates the most important
  behaviours: codes can only be redeemed once, balances accumulate correctly and refunds reduce
  balances.

## Directory structure

```
telegram-bonus-bot/
│
├── bot/                   # Source code for the Telegram bot
│   ├── __init__.py
│   ├── config.py         # Configuration via environment variables
│   ├── db.py             # Database engine and session factory
│   ├── models.py         # SQLAlchemy ORM models
│   ├── main.py           # Entry point for the bot
│   ├── handlers/         # Bot command handlers
│   │   ├── __init__.py
│   │   ├── start.py
│   │   ├── balance.py
│   │   ├── catalog.py
│   │   ├── redeem.py
│   │   └── admin.py
│   └── utils/            # Helper functions
│       ├── __init__.py
│       ├── code_utils.py
│       └── qr_utils.py
│
├── landing/               # FastAPI web server
│   ├── __init__.py
│   ├── app.py            # FastAPI application
│   ├── templates/
│   │   └── link.html     # Jinja2 template for link‑in‑bio page
│   └── static/
│       ├── css/
│       │   └── style.css
│       └── images/
│           └── logo.png  # Placeholder for your brand logo
│
├── migration/            # Alembic migrations
│   ├── env.py
│   ├── script.py.mako
│   └── versions/
│       └── 0001_initial.py
│
├── tests/                # pytest test suite
│   ├── __init__.py
│   ├── conftest.py
│   └── test_core.py
│
├── deploy/               # Deployment scripts
│   ├── start_local.sh
│   ├── start_prod.sh
│   ├── backup.sh
│   └── restore.sh
│
├── generate_codes.py     # Script to generate codes and QR images
├── requirements.txt      # Python dependencies
├── Dockerfile.bot        # Dockerfile for the Telegram bot
├── Dockerfile.web        # Dockerfile for the FastAPI web app
├── docker-compose.yml    # Compose configuration for production
├── .env.example          # Example environment variables
└── README.md             # Project overview and instructions
```

## Local development

1. **Install dependencies**:

   ```bash
   python3 -m venv venv
   source venv/bin/activate
   pip install -r requirements.txt
   ```

2. **Configure environment** – Copy `.env.example` to `.env` and fill in the values.  At minimum you
   need a Telegram bot token, admin IDs and a PostgreSQL DSN for local development.

3. **Run migrations**:

   ```bash
   export $(grep -v '^#' .env | xargs -d '\n')
   alembic upgrade head
   ```

4. **Start services**:

   ```bash
   # in one terminal start the web server
   uvicorn landing.app:app --reload --host 0.0.0.0 --port 8000

   # in another terminal start the bot
   python -m bot.main
   ```

5. **Generate test codes** (optional):

   ```bash
   python generate_codes.py --count 10 --value 20 --output-dir ./qr_codes
   ```
   The script writes new codes to the database, saves an Excel file and outputs PNG QR images into
   the specified directory.

6. **Run tests**:

   ```bash
   pytest
   ```

## Production deployment

1. Copy `.env.example` to `.env` and populate it with production values.  Include database
   credentials, bot token and external URLs.

2. Build and run using docker‑compose:

   ```bash
   docker-compose --env-file .env up --build -d
   ```

3. Visit `https://your-domain/u?code=<SAMPLE_CODE>` to test the landing page.  The bot should be
   reachable via the deep‑link button.

## Backups and restores

Use the scripts in `deploy/` to back up and restore your PostgreSQL data.  They rely on `pg_dump`
and `psql` being available in the container or host environment.  Adjust database connection
parameters as needed.

## License

This project is provided as an example and carries no warranty.  Feel free to adapt it to your
needs.