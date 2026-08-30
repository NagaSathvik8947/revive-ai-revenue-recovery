from datetime import datetime, timezone
from typing import Dict, Any, Optional
from app.schemas.webhook import NormalizedPaymentEvent


class EventNormalizer:
    """
    Normalizes official Razorpay webhook payloads into internal NormalizedPaymentEvent schemas.
    
    Isolates provider-specific JSON layout details (payload.payment.entity.*)
    from core internal business logic.
    """

    @staticmethod
    def normalize_razorpay_event(
        raw_payload: Dict[str, Any],
        x_razorpay_event_id: Optional[str] = None
    ) -> NormalizedPaymentEvent:
        """
        Normalizes a Razorpay webhook JSON payload.
        
        Args:
            raw_payload: Parsed JSON payload dictionary.
            x_razorpay_event_id: Authoritative event delivery ID from X-Razorpay-Event-Id header.
        """
        # Event type (e.g. payment.failed, payment.captured)
        event_type = raw_payload.get("event") or raw_payload.get("event_type") or "payment.failed"
        
        # Determine authoritative provider_event_id:
        # Priority 1: X-Razorpay-Event-Id header
        # Priority 2: root event_id in payload
        # Priority 3: root id in payload
        provider_event_id = (
            x_razorpay_event_id or
            raw_payload.get("event_id") or
            raw_payload.get("id")
        )
        
        # Extract Razorpay nested payload entity: payload.payment.entity
        payload_section = raw_payload.get("payload", {})
        payment_entity = {}
        if isinstance(payload_section, dict) and "payment" in payload_section:
            payment_entity = payload_section["payment"].get("entity", {})
        elif "payment" in raw_payload:
            payment_entity = raw_payload["payment"]
        elif "entity" in raw_payload and isinstance(raw_payload["entity"], dict):
            payment_entity = raw_payload["entity"]
        else:
            # Fallback for flat structure testing
            payment_entity = raw_payload

        # Payment details
        payment_id = payment_entity.get("id") or raw_payload.get("payment_id") or f"pay_unknown_{provider_event_id}"
        customer_id = payment_entity.get("customer_id") or raw_payload.get("customer_id")
        
        # Amount in paise (integer)
        amount_raw = (
            payment_entity.get("amount") if payment_entity.get("amount") is not None
            else raw_payload.get("amount", raw_payload.get("amount_paise", 0))
        )
        amount_paise = int(amount_raw)
        
        currency = payment_entity.get("currency") or raw_payload.get("currency") or "INR"
        payment_method = payment_entity.get("method") or raw_payload.get("payment_method")
        payment_status = payment_entity.get("status") or raw_payload.get("payment_status") or "failed"
        
        # Failure / Error information
        failure_code = (
            payment_entity.get("error_code") or 
            raw_payload.get("failure_code") or 
            raw_payload.get("error_code")
        )
        failure_reason = (
            payment_entity.get("error_description") or 
            payment_entity.get("error_reason") or 
            raw_payload.get("failure_reason") or 
            raw_payload.get("error_description")
        )
        
        # Timestamps
        occurred_timestamp = payment_entity.get("created_at") or raw_payload.get("created_at")
        occurred_at: Optional[datetime] = None
        if occurred_timestamp:
            try:
                if isinstance(occurred_timestamp, (int, float)):
                    occurred_at = datetime.fromtimestamp(occurred_timestamp, tz=timezone.utc)
                elif isinstance(occurred_timestamp, str):
                    occurred_at = datetime.fromisoformat(occurred_timestamp.replace("Z", "+00:00"))
            except Exception:
                occurred_at = None

        if not provider_event_id:
            # Fallback provider event ID generation if absent
            provider_event_id = f"evt_{payment_id}_{event_type}"

        return NormalizedPaymentEvent(
            provider_event_id=str(provider_event_id),
            provider="razorpay",
            event_type=str(event_type),
            payment_id=str(payment_id),
            customer_id=str(customer_id) if customer_id else None,
            amount_paise=amount_paise,
            currency=str(currency),
            payment_method=str(payment_method) if payment_method else None,
            payment_status=str(payment_status),
            failure_code=str(failure_code) if failure_code else None,
            failure_reason=str(failure_reason) if failure_reason else None,
            raw_payload=raw_payload,
            occurred_at=occurred_at
        )
