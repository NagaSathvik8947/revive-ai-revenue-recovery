# REVIVE Backend Service

**Status:** Phase 1 — Backend Foundation Established  
**Service:** FastAPI Ingestion & Event Processing Core  

---

## Architecture Overview

The REVIVE backend handles event ingestion, telemetry normalization, deterministic detection, and transaction audit logging.

```
Razorpay Webhook Payload
          │
          ▼
  POST /api/v1/webhooks/razorpay
          │
          ▼
   EventNormalizer (Isolates provider JSON layout)
          │
          ▼
   PaymentEvent Repository (Persists raw/normalized telemetry)
          │
          ▼
   RecoveryDetector (Deterministic Rule: payment.failed AND amount_paise > 0)
          │
          ▼
 ┌────────┴────────┐
 │                 │
 (Triggers)        (No trigger)
 │                 │
 ▼                 ▼
RecoveryCase       Done (PaymentEvent stored)
(status: DETECTED)
 │
 ▼
AuditLog (CASE_CREATED)
```

> **Note on Razorpay Integration Status:** Full production HMAC SHA256 webhook signature verification (`X-Razorpay-Signature`) and Razorpay API execution client will be implemented during subsequent integration phases. Currently, webhook ingestion operates in development test mode.

---

## Local Setup & Development Instructions

### 1. Prerequisites

- Python 3.10+ (Python 3.11 or 3.12 recommended)
- `pip` package manager

### 2. Create Virtual Environment

Navigate to the `backend/` directory:

```bash
cd backend
python -m venv venv
```

Activate the virtual environment:

- **Windows (PowerShell):**
  ```powershell
  .\venv\Scripts\Activate.ps1
  ```
- **Linux / macOS:**
  ```bash
  source venv/bin/activate
  ```

### 3. Install Dependencies

```bash
pip install -r requirements.txt
```

### 4. Configuration (`DATABASE_URL`)

Copy `.env.example` to create your local `.env` file:

- **Windows (PowerShell):**
  ```powershell
  Copy-Item .env.example .env
  ```
- **Linux / macOS:**
  ```bash
  cp .env.example .env
  ```

By default, `DATABASE_URL` in `.env.example` points to PostgreSQL:
```env
DATABASE_URL=postgresql://postgres:postgres@localhost:5432/revive_db
```

For local testing without a running PostgreSQL instance, `sqlite:///./revive_dev.db` is supported as a fallback:
```env
DATABASE_URL=sqlite:///./revive_dev.db
```

### 5. Run FastAPI Server

Start the application with Uvicorn:

```bash
uvicorn app.main:app --reload --port 8000
```

Once running, interactive API documentation is available at:
- **Swagger UI:** [http://localhost:8000/docs](http://localhost:8000/docs)
- **ReDoc:** [http://localhost:8000/redoc](http://localhost:8000/redoc)
- **Health Check:** [http://localhost:8000/health](http://localhost:8000/health)

### 6. Run Test Suite

Run unit and integration tests using `pytest`:

```bash
pytest
```

To view verbose output and print statements:
```bash
pytest -v -s
```

---

## Database Models

- **`PaymentEvent` (`payment_events`):** Stores provider payment telemetry with a `UNIQUE` constraint on `provider_event_id`. All amounts are stored as integer currency units (`amount_paise`).
- **`RecoveryCase` (`recovery_cases`):** Tracks revenue-at-risk lifecycle. Initial status set to `DETECTED`. Linked 1-to-1 with `payment_events.id`.
- **`AuditLog` (`audit_logs`):** Stores event logs (`CASE_CREATED`) for complete auditability.
