from datetime import datetime, timezone
from typing import Optional, Any, Dict
from sqlalchemy import String, BigInteger, JSON, DateTime
from sqlalchemy.orm import Mapped, mapped_column, relationship
from app.db.base import Base


def utc_now() -> datetime:
    """Return explicit timezone-aware UTC datetime."""
    return datetime.now(timezone.utc)


class PaymentEvent(Base):
    """
    PaymentEvent ORM Model.
    
    Represents raw and normalized payment event telemetry.
    Primary database: PostgreSQL. Uses portable SQLAlchemy JSON.
    """

    __tablename__ = "payment_events"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    provider_event_id: Mapped[str] = mapped_column(
        String(255), unique=True, index=True, nullable=False
    )
    provider: Mapped[str] = mapped_column(String(64), nullable=False, default="razorpay")
    event_type: Mapped[str] = mapped_column(String(128), nullable=False, index=True)
    payment_id: Mapped[str] = mapped_column(String(255), nullable=False, index=True)
    customer_id: Mapped[Optional[str]] = mapped_column(String(255), nullable=True, index=True)
    
    # Financial amount in smallest currency unit (paise for INR). NEVER float.
    amount_paise: Mapped[int] = mapped_column(BigInteger, nullable=False)
    currency: Mapped[str] = mapped_column(String(10), nullable=False, default="INR")
    
    payment_method: Mapped[Optional[str]] = mapped_column(String(64), nullable=True)
    payment_status: Mapped[str] = mapped_column(String(64), nullable=False)
    failure_code: Mapped[Optional[str]] = mapped_column(String(128), nullable=True)
    failure_reason: Mapped[Optional[str]] = mapped_column(String(512), nullable=True)
    
    # Portable SQLAlchemy JSON type
    raw_payload: Mapped[Dict[str, Any]] = mapped_column(JSON, nullable=False)
    
    received_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=utc_now
    )
    occurred_at: Mapped[Optional[datetime]] = mapped_column(
        DateTime(timezone=True), nullable=True
    )

    # Relationships
    recovery_case: Mapped[Optional["RecoveryCase"]] = relationship(
        "RecoveryCase", back_populates="payment_event", uselist=False, cascade="all, delete-orphan"
    )

    def __repr__(self) -> str:
        return (
            f"<PaymentEvent(id={self.id}, provider_event_id='{self.provider_event_id}', "
            f"event_type='{self.event_type}', amount_paise={self.amount_paise})>"
        )
