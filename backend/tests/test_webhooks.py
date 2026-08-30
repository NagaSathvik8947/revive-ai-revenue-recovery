from fastapi import status
from app.models.payment_event import PaymentEvent
from app.models.recovery_case import RecoveryCase
from app.models.audit_log import AuditLog


def test_payment_failed_creates_event_and_recovery_case(client, db_session):
    """
    Test: payment.failed with positive amount creates PaymentEvent, RecoveryCase, and AuditLog.
    """
    payload = {
        "event_id": "evt_test_failed_101",
        "event": "payment.failed",
        "payload": {
            "payment": {
                "entity": {
                    "id": "pay_test_failed_101",
                    "amount": 75000,  # 750.00 INR (in paise)
                    "currency": "INR",
                    "status": "failed",
                    "method": "card",
                    "customer_id": "cust_99",
                    "error_code": "BAD_REQUEST_ERROR",
                    "error_description": "Payment failed due to insufficient funds."
                }
            }
        }
    }

    response = client.post("/api/v1/webhooks/razorpay", json=payload)
    assert response.status_code == status.HTTP_200_OK

    data = response.json()
    assert data["status"] == "success"
    assert data["provider_event_id"] == "evt_test_failed_101"
    assert data["case_created"] is True
    assert data["is_duplicate"] is False
    assert data["case_id"] is not None

    # Verify DB state
    event = db_session.query(PaymentEvent).filter_by(provider_event_id="evt_test_failed_101").first()
    assert event is not None
    assert event.amount_paise == 75000
    assert event.event_type == "payment.failed"

    case = db_session.query(RecoveryCase).filter_by(payment_event_id=event.id).first()
    assert case is not None
    assert case.case_status == "DETECTED"
    assert case.amount_at_risk_paise == 75000

    audit = db_session.query(AuditLog).filter_by(case_id=case.id).first()
    assert audit is not None
    assert audit.action_type == "CASE_CREATED"
    assert audit.actor == "SYSTEM"
    assert "Recovery case created" in audit.message


def test_duplicate_provider_event_id_idempotency(client, db_session):
    """
    Test: Duplicate provider_event_id does not create duplicate PaymentEvent or RecoveryCase.
    """
    payload = {
        "event_id": "evt_duplicate_202",
        "event": "payment.failed",
        "payload": {
            "payment": {
                "entity": {
                    "id": "pay_duplicate_202",
                    "amount": 120000,
                    "currency": "INR",
                    "status": "failed"
                }
            }
        }
    }

    # First request
    res1 = client.post("/api/v1/webhooks/razorpay", json=payload)
    assert res1.status_code == status.HTTP_200_OK
    d1 = res1.json()
    assert d1["case_created"] is True
    assert d1["is_duplicate"] is False

    # Second request (duplicate payload)
    res2 = client.post("/api/v1/webhooks/razorpay", json=payload)
    assert res2.status_code == status.HTTP_200_OK
    d2 = res2.json()
    assert d2["case_created"] is False
    assert d2["is_duplicate"] is True
    assert d2["case_id"] == d1["case_id"]

    # Verify database counts
    event_count = db_session.query(PaymentEvent).filter_by(provider_event_id="evt_duplicate_202").count()
    assert event_count == 1

    case_count = db_session.query(RecoveryCase).filter_by(payment_id="pay_duplicate_202").count()
    assert case_count == 1


def test_successful_payment_does_not_create_recovery_case(client, db_session):
    """
    Test: payment.captured creates a PaymentEvent but NO RecoveryCase.
    """
    payload = {
        "event_id": "evt_success_303",
        "event": "payment.captured",
        "payload": {
            "payment": {
                "entity": {
                    "id": "pay_success_303",
                    "amount": 50000,
                    "currency": "INR",
                    "status": "captured"
                }
            }
        }
    }

    response = client.post("/api/v1/webhooks/razorpay", json=payload)
    assert response.status_code == status.HTTP_200_OK
    data = response.json()

    assert data["status"] == "success"
    assert data["case_created"] is False
    assert data["case_id"] is None

    # Verify DB state
    event = db_session.query(PaymentEvent).filter_by(provider_event_id="evt_success_303").first()
    assert event is not None

    case = db_session.query(RecoveryCase).filter_by(payment_event_id=event.id).first()
    assert case is None


def test_failed_payment_zero_amount_does_not_create_recovery_case(client, db_session):
    """
    Edge case: payment.failed with zero amount does not create a RecoveryCase.
    """
    payload = {
        "event_id": "evt_zero_404",
        "event": "payment.failed",
        "payload": {
            "payment": {
                "entity": {
                    "id": "pay_zero_404",
                    "amount": 0,
                    "currency": "INR",
                    "status": "failed"
                }
            }
        }
    }

    response = client.post("/api/v1/webhooks/razorpay", json=payload)
    assert response.status_code == status.HTTP_200_OK
    data = response.json()

    assert data["case_created"] is False
    assert data["case_id"] is None


def test_malformed_webhook_returns_4xx_no_persistence(client, db_session):
    """
    Validation Test (Correction 7):
    Malformed or invalid JSON payload returns a controlled 4xx response,
    without persisting any PaymentEvent or RecoveryCase records in the database.
    """
    # Malformed payload: missing required JSON object layout / non-dict payload
    response = client.post(
        "/api/v1/webhooks/razorpay",
        content="not_a_valid_json_string",
        headers={"Content-Type": "application/json"}
    )

    # Must return controlled 4xx status (422 Unprocessable Entity for invalid JSON)
    assert 400 <= response.status_code < 500
    assert response.status_code != 500

    # Verify zero database records persisted
    event_count = db_session.query(PaymentEvent).count()
    assert event_count == 0

    case_count = db_session.query(RecoveryCase).count()
    assert case_count == 0
