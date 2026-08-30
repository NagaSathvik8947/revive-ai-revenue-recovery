from datetime import datetime, timezone
from typing import Optional, Any, Dict
from sqlalchemy import String, Text, JSON, DateTime, ForeignKey
from sqlalchemy.orm import Mapped, mapped_column, relationship
from app.db.base import Base


def utc_now() -> datetime:
    """Return explicit timezone-aware UTC datetime."""
    return datetime.now(timezone.utc)


class AuditLog(Base):
    """
    AuditLog ORM Model.
    
    Logs all decisions, policy checks, system actions, and state transitions
    across the revenue recovery lifecycle. Uses portable SQLAlchemy JSON.
    """

    __tablename__ = "audit_logs"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    case_id: Mapped[Optional[int]] = mapped_column(
        ForeignKey("recovery_cases.id", ondelete="CASCADE"), nullable=True, index=True
    )
    action_type: Mapped[str] = mapped_column(String(128), nullable=False, index=True)
    actor: Mapped[str] = mapped_column(String(64), nullable=False, default="SYSTEM")
    message: Mapped[str] = mapped_column(Text, nullable=False)
    metadata_json: Mapped[Optional[Dict[str, Any]]] = mapped_column(JSON, nullable=True)
    
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=utc_now
    )

    # Relationships
    recovery_case: Mapped[Optional["RecoveryCase"]] = relationship(
        "RecoveryCase", back_populates="audit_logs"
    )

    def __repr__(self) -> str:
        return (
            f"<AuditLog(id={self.id}, case_id={self.case_id}, "
            f"action_type='{self.action_type}', actor='{self.actor}')>"
        )
