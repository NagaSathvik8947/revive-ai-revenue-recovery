from typing import Optional, Dict, Any
from sqlalchemy.orm import Session
from sqlalchemy import select
from app.models.payment_event import PaymentEvent
from app.models.recovery_case import RecoveryCase
from app.models.audit_log import AuditLog


class RecoveryCaseRepository:
    """Repository encapsulating database operations for RecoveryCase and AuditLog records."""

    @staticmethod
    def get_by_payment_event_id(db: Session, payment_event_id: int) -> Optional[RecoveryCase]:
        """Fetch RecoveryCase by linked PaymentEvent ID."""
        stmt = select(RecoveryCase).where(RecoveryCase.payment_event_id == payment_event_id)
        return db.execute(stmt).scalar_one_or_none()

    @staticmethod
    def create_case(db: Session, payment_event: PaymentEvent) -> RecoveryCase:
        """Create a new RecoveryCase linked to a failed PaymentEvent."""
        recovery_case = RecoveryCase(
            payment_event_id=payment_event.id,
            payment_id=payment_event.payment_id,
            customer_id=payment_event.customer_id,
            amount_at_risk_paise=payment_event.amount_paise,
            case_status="DETECTED",
            recovery_attempt_count=0,
            recovered_amount_paise=0
        )
        db.add(recovery_case)
        db.flush()  # Populate recovery_case.id
        return recovery_case

    @staticmethod
    def create_audit_log(
        db: Session,
        case_id: Optional[int],
        action_type: str,
        actor: str,
        message: str,
        metadata_json: Optional[Dict[str, Any]] = None
    ) -> AuditLog:
        """Create an AuditLog record linked to a recovery case."""
        audit_log = AuditLog(
            case_id=case_id,
            action_type=action_type,
            actor=actor,
            message=message,
            metadata_json=metadata_json
        )
        db.add(audit_log)
        db.flush()
        return audit_log
