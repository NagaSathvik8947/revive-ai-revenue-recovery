from datetime import datetime
from typing import Optional, Dict, Any
from pydantic import BaseModel, Field


class NormalizedPaymentEvent(BaseModel):
    """Normalized internal representation of a payment event."""
    provider_event_id: str = Field(..., description="Unique provider event ID (e.g. event_id from Razorpay webhook)")
    provider: str = Field(default="razorpay", description="Payment provider identifier")
    event_type: str = Field(..., description="Standardized event type string (e.g. payment.failed)")
    payment_id: str = Field(..., description="Unique payment transaction ID")
    customer_id: Optional[str] = Field(default=None, description="Customer ID if available")
    amount_paise: int = Field(..., description="Transaction amount in smallest currency unit (paise)")
    currency: str = Field(default="INR", description="Currency code")
    payment_method: Optional[str] = Field(default=None, description="Payment method (e.g. card, upi, netbanking)")
    payment_status: str = Field(..., description="Status of payment (e.g. failed, captured, authorized)")
    failure_code: Optional[str] = Field(default=None, description="Standardized failure code")
    failure_reason: Optional[str] = Field(default=None, description="Human readable failure reason")
    raw_payload: Dict[str, Any] = Field(..., description="Raw provider webhook payload JSON")
    occurred_at: Optional[datetime] = Field(default=None, description="Timestamp when event occurred at provider")


class WebhookResponse(BaseModel):
    """API Response payload returned by webhook ingestion endpoints."""
    status: str = Field(..., json_schema_extra={"example": "success"})
    message: str = Field(..., json_schema_extra={"example": "Event processed successfully."})
    provider_event_id: str
    payment_event_id: Optional[int] = None
    case_id: Optional[int] = None
    case_created: bool = False
    is_duplicate: bool = False
