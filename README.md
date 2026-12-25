# Credit-Based Async Job Service



## Setup

Create and activate a virtual environment, then install dependencies:

```bash
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
```

Copy `.env.example` to `.env` :

```bash
cp .env.example .env
```

Run migrations and seed sample tenants:

```bash
python manage.py migrate
python manage.py seed_tenants
```

`seed_tenants` creates two sample tenants (`Acme Corp` and `Globex Inc`) and prints their `X-API-Key` values.

## Running the Server

```bash
python manage.py runserver
```

## API Endpoints

All job endpoints require the `X-API-Key` header.

### Submit a Job

```bash
curl -X POST http://127.0.0.1:8000/api/jobs/ \
  -H "Content-Type: application/json" \
  -H "X-API-Key: <your-api-key>" \
  -H "Idempotency-Key: job-123" \
  -d '{"report": "monthly"}'
```

- Returns `201 Created` when a new job is queued.
- Returns `200 OK` with the existing job if the same `Idempotency-Key` and payload are retried.
- Returns `409 Conflict` if the same `Idempotency-Key` is reused with a different payload.
- Returns `402 Payment Required` if the tenant has 0 credits.

### Check Job Status

```bash
curl http://127.0.0.1:8000/api/jobs/<job_id>/ \
  -H "X-API-Key: <your-api-key>"
```

Jobs transition from `PENDING` -> `PROCESSING` -> `COMPLETED` or `FAILED`.

## Running Tests

```bash
python manage.py test
```


