from typing import Dict, Any
from sqlalchemy.orm import Session
from sqlalchemy.exc import IntegrityError
from app.repositories.payment_events import PaymentEventRepository
from app.repositories.recovery_cases import RecoveryCaseRepository
from app.services.event_normalizer import EventNormalizer
from app.services.recovery_detector import RecoveryDetector
from app.schemas.webhook import WebhookResponse


class EventProcessor:
    """
    Orchestrates webhook event ingestion, transaction management, detection, and auditing.
    
    Transaction Boundary:
    The service layer owns the database transaction boundary. PaymentEvent creation,
    RecoveryCase creation, and AuditLog creation are committed atomically in a single
    logical transaction. If any failure occurs, the entire transaction is rolled back.
    """

    @staticmethod
    def process_webhook_event(db: Session, raw_payload: Dict[str, Any]) -> WebhookResponse:
        """
        Processes an incoming webhook payload atomically within a single database transaction boundary.
        Guarantees idempotency via application-level checks and database UNIQUE constraints.
        """
        # Step 1: Normalize raw provider payload into internal schema
        normalized_event = EventNormalizer.normalize_razorpay_event(raw_payload)

        # Step 2: Application-level Idempotency Check (Fast path)
        existing_event = PaymentEventRepository.get_by_provider_event_id(
            db, normalized_event.provider_event_id
        )
        if existing_event:
            existing_case = RecoveryCaseRepository.get_by_payment_event_id(db, existing_event.id)
            return WebhookResponse(
                status="success",
                message="Duplicate event received; event already processed safely.",
                provider_event_id=existing_event.provider_event_id,
                payment_event_id=existing_event.id,
                case_id=existing_case.id if existing_case else None,
                case_created=False,
                is_duplicate=True
            )

        # Step 3: Atomic Single Transaction Boundary
        try:
            payment_event = PaymentEventRepository.create(db, normalized_event)
            case_created = False
            case_id = None

            # Step 4: Evaluate Deterministic Recovery Detection Rule
            if RecoveryDetector.should_create_recovery_case(normalized_event):
                recovery_case = RecoveryCaseRepository.create_case(db, payment_event)
                RecoveryCaseRepository.create_audit_log(
                    db,
                    case_id=recovery_case.id,
                    action_type="CASE_CREATED",
                    actor="SYSTEM",
                    message="Recovery case created from failed payment event.",
                    metadata_json={
                        "payment_id": payment_event.payment_id,
                        "amount_paise": payment_event.amount_paise,
                        "failure_code": payment_event.failure_code
                    }
                )
                case_created = True
                case_id = recovery_case.id

            # Atomic commit for PaymentEvent + RecoveryCase + AuditLog
            db.commit()
            db.refresh(payment_event)

            return WebhookResponse(
                status="success",
                message="Payment event processed successfully.",
                provider_event_id=payment_event.provider_event_id,
                payment_event_id=payment_event.id,
                case_id=case_id,
                case_created=case_created,
                is_duplicate=False
            )

        except IntegrityError:
            # Step 5: Database-level Idempotency Guard (Handles concurrent duplicate requests safely)
            db.rollback()
            existing_event = PaymentEventRepository.get_by_provider_event_id(
                db, normalized_event.provider_event_id
            )
            if existing_event:
                existing_case = RecoveryCaseRepository.get_by_payment_event_id(db, existing_event.id)
                return WebhookResponse(
                    status="success",
                    message="Duplicate event received during concurrent request; handled safely.",
                    provider_event_id=existing_event.provider_event_id,
                    payment_event_id=existing_event.id,
                    case_id=existing_case.id if existing_case else None,
                    case_created=False,
                    is_duplicate=True
                )
            raise
        except Exception:
            # Ensure rollback on any unexpected exception to prevent partial database state
            db.rollback()
            raise
