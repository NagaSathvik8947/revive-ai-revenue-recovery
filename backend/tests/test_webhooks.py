import json
import hmac
import hashlib
from fastapi import status
from app.core.config import settings
from app.models.payment_event import PaymentEvent
from app.models.recovery_case import RecoveryCase
from app.models.audit_log import AuditLog

TEST_WEBHOOK_SECRET = "test_razorpay_secret_key_2026"


def compute_signature(raw_body_bytes: bytes, secret: str = TEST_WEBHOOK_SECRET) -> str:
    """Helper to compute valid HMAC SHA256 signature for test payloads."""
    return hmac.new(
        key=secret.encode("utf-8"),
        msg=raw_body_bytes,
        digestmod=hashlib.sha256
    ).hexdigest()


def test_valid_razorpay_signature_accepted(client, db_session, monkeypatch):
    """
    Test 1: Valid HMAC-SHA256 signature is accepted with HTTP 200.
    """
    monkeypatch.setattr(settings, "RAZORPAY_WEBHOOK_SECRET", TEST_WEBHOOK_SECRET)
    monkeypatch.setattr(settings, "DEV_SIMULATED_WEBHOOKS_ENABLED", False)

    payload = {
        "entity": "event",
        "event": "payment.failed",
        "payload": {
            "payment": {
                "entity": {
                    "id": "pay_valid_sig_101",
                    "amount": 50000,
                    "currency": "INR",
                    "status": "failed",
                    "error_code": "BAD_REQUEST_ERROR",
                    "error_description": "Card expired."
                }
            }
        }
    }
    raw_bytes = json.dumps(payload).encode("utf-8")
    sig = compute_signature(raw_bytes, TEST_WEBHOOK_SECRET)

    headers = {
        "Content-Type": "application/json",
        "X-Razorpay-Signature": sig,
        "X-Razorpay-Event-Id": "evt_valid_sig_101"
    }

    response = client.post("/api/v1/webhooks/razorpay", content=raw_bytes, headers=headers)
    assert response.status_code == status.HTTP_200_OK

    data = response.json()
    assert data["status"] == "success"
    assert data["provider_event_id"] == "evt_valid_sig_101"
    assert data["case_created"] is True


def test_invalid_razorpay_signature_rejected(client, db_session, monkeypatch):
    """
    Test 2: Invalid HMAC-SHA256 signature returns 401 Unauthorized and zero DB records.
    """
    monkeypatch.setattr(settings, "RAZORPAY_WEBHOOK_SECRET", TEST_WEBHOOK_SECRET)
    monkeypatch.setattr(settings, "DEV_SIMULATED_WEBHOOKS_ENABLED", False)

    payload = {"event": "payment.failed", "payload": {"payment": {"entity": {"id": "pay_bad_sig"}}}}
    raw_bytes = json.dumps(payload).encode("utf-8")

    headers = {
        "Content-Type": "application/json",
        "X-Razorpay-Signature": "invalid_signature_hash_value",
        "X-Razorpay-Event-Id": "evt_bad_sig_202"
    }

    response = client.post("/api/v1/webhooks/razorpay", content=raw_bytes, headers=headers)
    assert response.status_code == status.HTTP_401_UNAUTHORIZED

    # Verify 0 DB records created
    assert db_session.query(PaymentEvent).count() == 0
    assert db_session.query(RecoveryCase).count() == 0


def test_missing_razorpay_signature_rejected(client, db_session, monkeypatch):
    """
    Test 3: Missing signature when secret is configured returns 401 Unauthorized.
    """
    monkeypatch.setattr(settings, "RAZORPAY_WEBHOOK_SECRET", TEST_WEBHOOK_SECRET)
    monkeypatch.setattr(settings, "DEV_SIMULATED_WEBHOOKS_ENABLED", False)

    payload = {"event": "payment.failed", "payload": {"payment": {"entity": {"id": "pay_no_sig"}}}}
    raw_bytes = json.dumps(payload).encode("utf-8")

    headers = {
        "Content-Type": "application/json",
        "X-Razorpay-Event-Id": "evt_no_sig_303"
    }

    response = client.post("/api/v1/webhooks/razorpay", content=raw_bytes, headers=headers)
    assert response.status_code == status.HTTP_401_UNAUTHORIZED
    assert db_session.query(PaymentEvent).count() == 0


def test_razorpay_payment_failed_creates_pipeline(client, db_session, monkeypatch):
    """
    Test 4: Official nested Razorpay payment.failed payload creates PaymentEvent, RecoveryCase, and AuditLog.
    """
    monkeypatch.setattr(settings, "RAZORPAY_WEBHOOK_SECRET", TEST_WEBHOOK_SECRET)
    monkeypatch.setattr(settings, "DEV_SIMULATED_WEBHOOKS_ENABLED", False)

    payload = {
        "entity": "event",
        "account_id": "acc_test_razorpay",
        "event": "payment.failed",
        "contains": ["payment"],
        "payload": {
            "payment": {
                "entity": {
                    "id": "pay_failed_razorpay_404",
                    "entity": "payment",
                    "amount": 99000,  # 990.00 INR (in paise)
                    "currency": "INR",
                    "status": "failed",
                    "method": "upi",
                    "customer_id": "cust_rzp_123",
                    "error_code": "PAYMENT_CANCELLED",
                    "error_description": "User cancelled UPI payment on app.",
                    "created_at": 1700000000
                }
            }
        },
        "created_at": 1700000000
    }
    raw_bytes = json.dumps(payload).encode("utf-8")
    sig = compute_signature(raw_bytes, TEST_WEBHOOK_SECRET)

    headers = {
        "Content-Type": "application/json",
        "X-Razorpay-Signature": sig,
        "X-Razorpay-Event-Id": "evt_rzp_failed_404"
    }

    response = client.post("/api/v1/webhooks/razorpay", content=raw_bytes, headers=headers)
    assert response.status_code == status.HTTP_200_OK

    data = response.json()
    assert data["status"] == "success"
    assert data["provider_event_id"] == "evt_rzp_failed_404"
    assert data["case_created"] is True
    assert data["is_duplicate"] is False

    # Verify DB state
    event = db_session.query(PaymentEvent).filter_by(provider_event_id="evt_rzp_failed_404").first()
    assert event is not None
    assert event.payment_id == "pay_failed_razorpay_404"
    assert event.amount_paise == 99000
    assert event.failure_code == "PAYMENT_CANCELLED"

    case = db_session.query(RecoveryCase).filter_by(payment_event_id=event.id).first()
    assert case is not None
    assert case.case_status == "DETECTED"
    assert case.amount_at_risk_paise == 99000

    audit = db_session.query(AuditLog).filter_by(case_id=case.id).first()
    assert audit is not None
    assert audit.action_type == "CASE_CREATED"
    assert audit.actor == "SYSTEM"


def test_duplicate_x_razorpay_event_id_idempotency(client, db_session, monkeypatch):
    """
    Test 5: Duplicate X-Razorpay-Event-Id returns is_duplicate=True without creating duplicate DB records.
    """
    monkeypatch.setattr(settings, "RAZORPAY_WEBHOOK_SECRET", TEST_WEBHOOK_SECRET)
    monkeypatch.setattr(settings, "DEV_SIMULATED_WEBHOOKS_ENABLED", False)

    payload = {
        "event": "payment.failed",
        "payload": {
            "payment": {
                "entity": {
                    "id": "pay_dup_505",
                    "amount": 150000,
                    "currency": "INR",
                    "status": "failed"
                }
            }
        }
    }
    raw_bytes = json.dumps(payload).encode("utf-8")
    sig = compute_signature(raw_bytes, TEST_WEBHOOK_SECRET)

    headers = {
        "Content-Type": "application/json",
        "X-Razorpay-Signature": sig,
        "X-Razorpay-Event-Id": "evt_dup_header_505"
    }

    # Request 1
    res1 = client.post("/api/v1/webhooks/razorpay", content=raw_bytes, headers=headers)
    assert res1.status_code == status.HTTP_200_OK
    d1 = res1.json()
    assert d1["case_created"] is True
    assert d1["is_duplicate"] is False

    # Request 2 (Duplicate with same X-Razorpay-Event-Id header)
    res2 = client.post("/api/v1/webhooks/razorpay", content=raw_bytes, headers=headers)
    assert res2.status_code == status.HTTP_200_OK
    d2 = res2.json()
    assert d2["case_created"] is False
    assert d2["is_duplicate"] is True
    assert d2["case_id"] == d1["case_id"]

    # Verify counts in DB remain exactly 1
    assert db_session.query(PaymentEvent).filter_by(provider_event_id="evt_dup_header_505").count() == 1
    assert db_session.query(RecoveryCase).filter_by(payment_id="pay_dup_505").count() == 1


def test_razorpay_payment_captured_no_recovery_case(client, db_session, monkeypatch):
    """
    Test 6: Razorpay payment.captured event persists PaymentEvent but does NOT create RecoveryCase.
    """
    monkeypatch.setattr(settings, "RAZORPAY_WEBHOOK_SECRET", TEST_WEBHOOK_SECRET)
    monkeypatch.setattr(settings, "DEV_SIMULATED_WEBHOOKS_ENABLED", False)

    payload = {
        "event": "payment.captured",
        "payload": {
            "payment": {
                "entity": {
                    "id": "pay_captured_606",
                    "amount": 250000,
                    "currency": "INR",
                    "status": "captured"
                }
            }
        }
    }
    raw_bytes = json.dumps(payload).encode("utf-8")
    sig = compute_signature(raw_bytes, TEST_WEBHOOK_SECRET)

    headers = {
        "Content-Type": "application/json",
        "X-Razorpay-Signature": sig,
        "X-Razorpay-Event-Id": "evt_captured_606"
    }

    response = client.post("/api/v1/webhooks/razorpay", content=raw_bytes, headers=headers)
    assert response.status_code == status.HTTP_200_OK

    data = response.json()
    assert data["status"] == "success"
    assert data["case_created"] is False
    assert data["case_id"] is None

    # Verify DB state
    event = db_session.query(PaymentEvent).filter_by(provider_event_id="evt_captured_606").first()
    assert event is not None

    case = db_session.query(RecoveryCase).filter_by(payment_event_id=event.id).first()
    assert case is None


def test_malformed_webhook_returns_4xx_no_persistence(client, db_session):
    """
    Test 7: Malformed non-JSON payload returns 4xx status and zero DB persistence.
    """
    response = client.post(
        "/api/v1/webhooks/razorpay",
        content="malformed_raw_bytes_not_json",
        headers={"Content-Type": "application/json"}
    )
    assert 400 <= response.status_code < 500
    assert db_session.query(PaymentEvent).count() == 0
    assert db_session.query(RecoveryCase).count() == 0
