from datetime import datetime, timezone
from typing import Optional, List
from sqlalchemy import String, BigInteger, Float, Text, Integer, DateTime, ForeignKey
from sqlalchemy.orm import Mapped, mapped_column, relationship
from app.db.base import Base


def utc_now() -> datetime:
    """Return explicit timezone-aware UTC datetime."""
    return datetime.now(timezone.utc)


class RecoveryCase(Base):
    """
    RecoveryCase ORM Model.
    
    Represents revenue-at-risk recovery tracking lifecycle initiated upon detection
    of a recoverable payment failure.
    """

    __tablename__ = "recovery_cases"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    payment_event_id: Mapped[int] = mapped_column(
        ForeignKey("payment_events.id", ondelete="CASCADE"), unique=True, nullable=False, index=True
    )
    payment_id: Mapped[str] = mapped_column(String(255), nullable=False, index=True)
    customer_id: Mapped[Optional[str]] = mapped_column(String(255), nullable=True, index=True)
    
    # Financial amount in smallest currency unit (paise). NEVER float.
    amount_at_risk_paise: Mapped[int] = mapped_column(BigInteger, nullable=False)
    
    case_status: Mapped[str] = mapped_column(String(64), nullable=False, default="DETECTED", index=True)
    recovery_priority: Mapped[Optional[str]] = mapped_column(String(32), nullable=True)
    
    # AI-related reasoning fields (Nullable during detection phase)
    diagnosis: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    diagnosis_confidence: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    recommended_action: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    
    recovery_attempt_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    recovered_amount_paise: Mapped[int] = mapped_column(BigInteger, nullable=False, default=0)
    
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=utc_now
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=utc_now, onupdate=utc_now
    )

    # Relationships
    payment_event: Mapped["PaymentEvent"] = relationship(
        "PaymentEvent", back_populates="recovery_case"
    )
    audit_logs: Mapped[List["AuditLog"]] = relationship(
        "AuditLog", back_populates="recovery_case", cascade="all, delete-orphan"
    )

    def __repr__(self) -> str:
        return (
            f"<RecoveryCase(id={self.id}, payment_id='{self.payment_id}', "
            f"status='{self.case_status}', amount_at_risk_paise={self.amount_at_risk_paise})>"
        )
