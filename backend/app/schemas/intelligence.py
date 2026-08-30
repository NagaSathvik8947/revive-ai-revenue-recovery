from enum import Enum
from pydantic import BaseModel, Field


class DiagnosisCategory(str, Enum):
    """Standardized failure categories for revenue recovery diagnosis."""
    INSUFFICIENT_FUNDS = "INSUFFICIENT_FUNDS"
    AUTHENTICATION_FAILURE = "AUTHENTICATION_FAILURE"
    BANK_DECLINE = "BANK_DECLINE"
    NETWORK_OR_GATEWAY_FAILURE = "NETWORK_OR_GATEWAY_FAILURE"
    CUSTOMER_ACTION_REQUIRED = "CUSTOMER_ACTION_REQUIRED"
    EXPIRED_INSTRUMENT = "EXPIRED_INSTRUMENT"
    UNKNOWN = "UNKNOWN"


class RecoveryAction(str, Enum):
    """Standardized recovery strategy recommendation actions."""
    WAIT_AND_RETRY = "WAIT_AND_RETRY"
    SEND_PAYMENT_LINK = "SEND_PAYMENT_LINK"
    REQUEST_ALTERNATE_PAYMENT_METHOD = "REQUEST_ALTERNATE_PAYMENT_METHOD"
    ESCALATE_FOR_REVIEW = "ESCALATE_FOR_REVIEW"
    NO_ACTION = "NO_ACTION"


class RecoveryDecision(BaseModel):
    """Structured decision output produced by Recovery Intelligence v1."""
    diagnosis_category: DiagnosisCategory = Field(
        ..., description="Standardized root-cause category of the payment failure."
    )
    diagnosis_summary: str = Field(
        ..., description="Concise explanation of the diagnosed failure mode."
    )
    recommended_action: RecoveryAction = Field(
        ..., description="Recommended recovery intervention strategy."
    )
    confidence: float = Field(
        ..., ge=0.0, le=1.0, description="Confidence score between 0.0 and 1.0."
    )
    reasoning_summary: str = Field(
        ..., description="Justification explaining why this strategy was recommended."
    )
    requires_human_review: bool = Field(
        default=False,
        description="True if confidence is low (< 0.70) or manual review is required.",
    )
