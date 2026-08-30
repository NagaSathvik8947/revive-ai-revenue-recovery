from typing import Dict, Any
from fastapi import APIRouter, Depends, Header, HTTPException, status, Request
from sqlalchemy.orm import Session
from app.db.session import get_db
from app.core.config import settings
from app.core.security import verify_razorpay_signature
from app.services.event_processor import EventProcessor
from app.schemas.webhook import WebhookResponse

router = APIRouter(prefix="/webhooks", tags=["Webhooks"])


@router.post("/razorpay", response_model=WebhookResponse, status_code=status.HTTP_200_OK)
async def handle_razorpay_webhook(
    request: Request,
    payload: Dict[str, Any],
    x_razorpay_signature: str = Header(default=None),
    db: Session = Depends(get_db)
) -> WebhookResponse:
    """
    Ingest and process Razorpay webhook events.
    
    SECURITY & DEVELOPMENT NOTE:
    Real Razorpay HMAC SHA256 webhook signature verification is NOT YET IMPLEMENTED.
    Full verification using X-Razorpay-Signature will be completed during the 
    Razorpay integration phase.
    Current ingestion operates in unauthenticated dev mode controlled by `DEV_SIMULATED_WEBHOOKS_ENABLED`.
    """
    body_bytes = await request.body()
    is_valid, message = verify_razorpay_signature(
        payload_body=body_bytes,
        signature=x_razorpay_signature or "",
        secret=settings.RAZORPAY_WEBHOOK_SECRET or ""
    )
    
    if not is_valid:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail=f"Webhook authentication failed: {message}"
        )

    try:
        response = EventProcessor.process_webhook_event(db=db, raw_payload=payload)
        return response
    except ValueError as val_err:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Malformed webhook payload: {str(val_err)}"
        )
