# Webhook Receiver

A Django REST backend that receives webhook events, stores them in a database, enforces idempotency, and supports retrying failed events.

## Features

- **Receive webhooks** — POST events with `event_id`, `event_type`, and `payload`
- **Idempotency** — Duplicate `event_id` returns 200 "Duplicate ignored" (no duplicate rows)
- **Processing rules** — Events with `event_type` containing `"fail"` are marked failed; others are marked processed
- **Retry** — Retry failed events; optional `payload.force_success: true` to force success
- **List & filter** — GET webhooks with pagination (`limit`, `offset`) and optional `status` filter

---

## Setup

### Option 1: With Docker

**Prerequisites:** Docker and Docker Compose.

1. Clone the repo and go to the project root:
   ```bash
   cd webhook_receiver
   ```

2. (Optional) Create a `.env` file for overrides:
   ```env
   SECRET_KEY=your-secret-key
   DEBUG=False
   ALLOWED_HOSTS=localhost,127.0.0.1
   ```

3. Build and start the stack (PostgreSQL + web app):
   ```bash
   docker compose up --build -d
   ```

4. Migrations run automatically on startup. The API is available at **http://localhost:8000**.

5. To stop:
   ```bash
   docker compose down
   ```

### Option 2: Without Docker (local Python + DB)

**Prerequisites:** Python 3.12+, pip. For PostgreSQL: a running Postgres instance (or use SQLite and skip DB setup).

1. Clone the repo and go to the project root:
   ```bash
   cd webhook_receiver
   ```

2. Create and activate a virtual environment:
   ```bash
   python -m venv .venv
   .venv\Scripts\activate          # Windows
   # source .venv/bin/activate     # Linux / macOS
   ```

3. Install dependencies:
   ```bash
   pip install -r requirements.txt
   ```

4. Configure environment. Either use a `.env` file in the project root or set variables in your shell.

   **Using SQLite (no database setup):**  
   Create `.env` with:
   ```env
   SECRET_KEY=your-secret-key
   DEBUG=True
   ALLOWED_HOSTS=localhost,127.0.0.1
   ```
   Leave `DB_ENGINE` unset (or omit DB_* vars); Django will use SQLite.

   **Using PostgreSQL:**  
   Create `.env` with:
   ```env
   SECRET_KEY=your-secret-key
   DEBUG=True
   ALLOWED_HOSTS=localhost,127.0.0.1
   DB_ENGINE=django.db.backends.postgresql
   DB_NAME=webhook_receiver
   DB_USER=your_user
   DB_PASSWORD=your_password
   DB_HOST=localhost
   DB_PORT=5432
   ```
   Ensure the database exists (create it in Postgres if needed).

5. Run migrations (from the **inner** `webhook_receiver` directory where `manage.py` lives):
   ```bash
   cd webhook_receiver
   python manage.py migrate
   ```

6. Start the dev server:
   ```bash
   python manage.py runserver
   ```
   API base URL: **http://127.0.0.1:8000/** (or http://localhost:8000).

---

## API Endpoints

Base URL: **http://localhost:8000** (or your host/port).

| Method | Endpoint | Description |
|--------|----------|-------------|
| **GET** | `/webhooks/` | List webhook events. Query params: `status` (filter), `limit`, `offset` (pagination). |
| **POST** | `/webhooks/` | Create a webhook event. Body: `event_id`, `event_type`, `payload` (JSON). Idempotent: duplicate `event_id` → 200 "Duplicate ignored". |
| **POST** | `/webhooks/<event_id>/retry/` | Retry processing for a failed (or received) event. Optional body: `{"payload": {"force_success": true}}` to force success. 404 if not found; 200 "Event already processed" if already processed. |

### Postman collection

A Postman collection is included for all API endpoints. Import it in Postman via **File → Import** and select:

**`webhook_receiver.postman_collection.json`**

Set the collection/base URL variable to your API base (e.g. `http://localhost:8000`) if needed, then run the requests.

### Example requests

**Create event:**
```bash
curl -X POST http://localhost:8000/webhooks/ \
  -H "Content-Type: application/json" \
  -d '{"event_id": "9d4f5586-035f-49bf-8d00-c9b3eff9a83f", "event_type": "fail", "payload": {"force_success": false}}'
```

**Retry with force_success:**
```bash
curl -X POST http://localhost:8000/webhooks/9d4f5586-035f-49bf-8d00-c9b3eff9a83f/retry/ \
  -H "Content-Type: application/json" \
  -d '{"event_id": "9d4f5586-035f-49bf-8d00-c9b3eff9a83f", "event_type": "fail", "payload": {"force_success": true}}'
```

**List events (paginated, filter by status):**
```bash
curl "http://localhost:8000/webhooks/?status=processed&limit=10&offset=0"
```

---

## Running tests

From the project root, with your venv activated:

```bash
cd webhook_receiver
python -m pytest webhooks/tests.py -v
```

Or from the repo root (adjust path if your `pytest.ini` root is different):

```bash
.venv\Scripts\python -m pytest webhook_receiver\webhooks\tests.py -v
```

