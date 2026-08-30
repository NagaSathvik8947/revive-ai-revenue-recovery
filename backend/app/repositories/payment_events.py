from typing import Optional
from sqlalchemy.orm import Session
from sqlalchemy import select
from app.models.payment_event import PaymentEvent
from app.schemas.webhook import NormalizedPaymentEvent


class PaymentEventRepository:
    """Repository encapsulating database operations for PaymentEvent records."""

    @staticmethod
    def get_by_provider_event_id(db: Session, provider_event_id: str) -> Optional[PaymentEvent]:
        """Fetch a PaymentEvent record by provider_event_id."""
        stmt = select(PaymentEvent).where(PaymentEvent.provider_event_id == provider_event_id)
        return db.execute(stmt).scalar_one_or_none()

    @staticmethod
    def create(db: Session, normalized_event: NormalizedPaymentEvent) -> PaymentEvent:
        """Instantiate and add a new PaymentEvent record to the database session."""
        db_event = PaymentEvent(
            provider_event_id=normalized_event.provider_event_id,
            provider=normalized_event.provider,
            event_type=normalized_event.event_type,
            payment_id=normalized_event.payment_id,
            customer_id=normalized_event.customer_id,
            amount_paise=normalized_event.amount_paise,
            currency=normalized_event.currency,
            payment_method=normalized_event.payment_method,
            payment_status=normalized_event.payment_status,
            failure_code=normalized_event.failure_code,
            failure_reason=normalized_event.failure_reason,
            raw_payload=normalized_event.raw_payload,
            occurred_at=normalized_event.occurred_at
        )
        db.add(db_event)
        db.flush()  # Flush to populate db_event.id without committing
        return db_event
