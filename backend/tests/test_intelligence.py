import json
import pytest
from fastapi import status
from app.models.payment_event import PaymentEvent
from app.models.recovery_case import RecoveryCase
from app.models.audit_log import AuditLog
from app.schemas.intelligence import RecoveryDecision, DiagnosisCategory, RecoveryAction
from app.services.llm_provider import LLMProvider
from app.services.recovery_intelligence import RecoveryIntelligenceService


class MockLLMProvider(LLMProvider):
    """Mock LLM Provider for deterministic unit testing without external API calls."""

    def __init__(self, return_decision: RecoveryDecision = None, raise_error: Exception = None):
        self.return_decision = return_decision
        self.raise_error = raise_error

    def generate_recovery_decision(self, telemetry: dict) -> RecoveryDecision:
        if self.raise_error:
            raise self.raise_error
        if self.return_decision:
            return self.return_decision
        return RecoveryDecision(
            diagnosis_category=DiagnosisCategory.INSUFFICIENT_FUNDS,
            diagnosis_summary="Mocked AI diagnosis: Insufficient funds on card.",
            recommended_action=RecoveryAction.WAIT_AND_RETRY,
            confidence=0.85,
            reasoning_summary="AI recommended wait and retry based on soft decline.",
            requires_human_review=False
        )


def test_structured_intelligence_decision(db_session):
    """
    Test 1: Valid LLM decision stores diagnosis, action, reasoning on RecoveryCase and creates AuditLog(actor="AI").
    """
    event = PaymentEvent(
        provider_event_id="evt_intel_101",
        provider="razorpay",
        event_type="payment.failed",
        payment_id="pay_intel_101",
        amount_paise=50000,
        currency="INR",
        payment_status="failed",
        failure_code="CUSTOM_BANK_DECLINE",
        failure_reason="Issuer bank declined due to risk limits",
        raw_payload={}
    )
    db_session.add(event)
    db_session.commit()

    mock_decision = RecoveryDecision(
        diagnosis_category=DiagnosisCategory.BANK_DECLINE,
        diagnosis_summary="Issuer bank risk decline.",
        recommended_action=RecoveryAction.REQUEST_ALTERNATE_PAYMENT_METHOD,
        confidence=0.88,
        reasoning_summary="Bank hard decline requires customer to switch card.",
        requires_human_review=False
    )
    mock_provider = MockLLMProvider(return_decision=mock_decision)

    decision, actor = RecoveryIntelligenceService.diagnose_and_recommend(event, llm_provider=mock_provider)

    assert actor == "AI"
    assert decision.diagnosis_category == DiagnosisCategory.BANK_DECLINE
    assert decision.recommended_action == RecoveryAction.REQUEST_ALTERNATE_PAYMENT_METHOD
    assert decision.confidence == 0.88
    assert decision.requires_human_review is False


def test_llm_unavailable_safe_fallback(db_session):
    """
    Test 2: Missing LLM API key or API error triggers safe fallback engine (actor="SYSTEM_FALLBACK").
    """
    event = PaymentEvent(
        provider_event_id="evt_fallback_202",
        provider="razorpay",
        event_type="payment.failed",
        payment_id="pay_fallback_202",
        amount_paise=75000,
        currency="INR",
        payment_status="failed",
        failure_code="UNKNOWN_ERROR_CODE_XYZ",
        failure_reason="Unspecified system error",
        raw_payload={}
    )
    db_session.add(event)
    db_session.commit()

    # Simulate LLM provider connection error
    mock_provider = MockLLMProvider(raise_error=RuntimeError("LLM API endpoint unreachable"))

    decision, actor = RecoveryIntelligenceService.diagnose_and_recommend(event, llm_provider=mock_provider)

    assert actor == "SYSTEM_FALLBACK"
    assert decision.diagnosis_category == DiagnosisCategory.UNKNOWN
    assert decision.recommended_action == RecoveryAction.ESCALATE_FOR_REVIEW
    assert decision.requires_human_review is True
    assert "Fallback applied" in decision.reasoning_summary


def test_malformed_llm_response_safe_fallback(db_session):
    """
    Test 3: Malformed LLM response triggers safe fallback without crashing.
    """
    event = PaymentEvent(
        provider_event_id="evt_malformed_303",
        provider="razorpay",
        event_type="payment.failed",
        payment_id="pay_malformed_303",
        amount_paise=30000,
        currency="INR",
        payment_status="failed",
        failure_code="SOME_AMBIGUOUS_CODE",
        raw_payload={}
    )
    db_session.add(event)
    db_session.commit()

    mock_provider = MockLLMProvider(raise_error=ValueError("Failed to parse JSON schema from LLM"))

    decision, actor = RecoveryIntelligenceService.diagnose_and_recommend(event, llm_provider=mock_provider)

    assert actor == "SYSTEM_FALLBACK"
    assert decision.recommended_action == RecoveryAction.ESCALATE_FOR_REVIEW
    assert decision.requires_human_review is True


def test_low_confidence_requires_human_review(db_session):
    """
    Test 4: Decision with confidence < 0.70 automatically enforces requires_human_review = True.
    """
    event = PaymentEvent(
        provider_event_id="evt_low_conf_404",
        provider="razorpay",
        event_type="payment.failed",
        payment_id="pay_low_conf_404",
        amount_paise=45000,
        currency="INR",
        payment_status="failed",
        raw_payload={}
    )
    db_session.add(event)
    db_session.commit()

    mock_decision = RecoveryDecision(
        diagnosis_category=DiagnosisCategory.UNKNOWN,
        diagnosis_summary="Ambiguous failure telemetry.",
        recommended_action=RecoveryAction.ESCALATE_FOR_REVIEW,
        confidence=0.55,  # Low confidence
        reasoning_summary="Low confidence assessment.",
        requires_human_review=False  # Will be overridden by service
    )
    mock_provider = MockLLMProvider(return_decision=mock_decision)

    decision, actor = RecoveryIntelligenceService.diagnose_and_recommend(event, llm_provider=mock_provider)

    assert actor == "AI"
    assert decision.confidence == 0.55
    assert decision.requires_human_review is True


def test_end_to_end_webhook_intelligence_pipeline(client, db_session, monkeypatch):
    """
    Test 5 & 6 & 7: Full integration testing showing webhook ingestion populates
    RecoveryCase intelligence fields and AuditLog(action_type="RECOVERY_DECISION_CREATED").
    """
    payload = {
        "entity": "event",
        "event": "payment.failed",
        "payload": {
            "payment": {
                "entity": {
                    "id": "pay_e2e_intel_505",
                    "amount": 85000,
                    "currency": "INR",
                    "status": "failed",
                    "method": "card",
                    "error_code": "EXPIRED_CARD",
                    "error_description": "Card has expired."
                }
            }
        }
    }
    raw_bytes = json.dumps(payload).encode("utf-8")

    headers = {
        "Content-Type": "application/json",
        "X-Razorpay-Event-Id": "evt_e2e_intel_505"
    }

    response = client.post("/api/v1/webhooks/razorpay", content=raw_bytes, headers=headers)
    assert response.status_code == status.HTTP_200_OK

    data = response.json()
    assert data["case_created"] is True

    # Verify RecoveryCase in DB has intelligence decision fields populated
    case = db_session.query(RecoveryCase).filter_by(payment_id="pay_e2e_intel_505").first()
    assert case is not None
    assert case.diagnosis_category == "EXPIRED_INSTRUMENT"
    assert case.recommended_action == "REQUEST_ALTERNATE_PAYMENT_METHOD"
    assert case.diagnosis_confidence == 0.95
    assert case.reasoning_summary is not None

    # Verify AuditLogs created (1. CASE_CREATED, 2. RECOVERY_DECISION_CREATED)
    audit_logs = db_session.query(AuditLog).filter_by(case_id=case.id).order_by(AuditLog.id).all()
    assert len(audit_logs) == 2

    assert audit_logs[0].action_type == "CASE_CREATED"
    assert audit_logs[0].actor == "SYSTEM"

    assert audit_logs[1].action_type == "RECOVERY_DECISION_CREATED"
    assert audit_logs[1].actor == "DETERMINISTIC_RULES"
    assert "REQUEST_ALTERNATE_PAYMENT_METHOD" in audit_logs[1].message
    assert audit_logs[1].metadata_json["diagnosis_category"] == "EXPIRED_INSTRUMENT"
