"""
Security and Webhook Authentication Module.

IMPORTANT SECURITY NOTICE:
Full production Razorpay HMAC SHA256 webhook signature verification is NOT YET IMPLEMENTED.
Simulated webhook ingestion in Phase 1 is unauthenticated and permitted ONLY when 
`DEV_SIMULATED_WEBHOOKS_ENABLED=True` is explicitly set in development/test configurations.
"""

from typing import Tuple
from app.core.config import settings


def verify_razorpay_signature(payload_body: bytes, signature: str, secret: str) -> Tuple[bool, str]:
    """
    Razorpay Webhook Signature Verification Handler.

    Returns:
        Tuple[bool, str]: (is_authenticated, status_message)

    SECURITY WARNING:
        Real HMAC SHA256 signature verification will be implemented in the Razorpay integration phase.
        Current development mode permits unauthenticated payloads ONLY if DEV_SIMULATED_WEBHOOKS_ENABLED is True.
    """
    # Real signature verification logic (Unimplemented for Phase 1)
    if secret and signature:
        # Placeholder for full HMAC comparison during Razorpay Integration Phase
        pass

    if settings.DEV_SIMULATED_WEBHOOKS_ENABLED:
        return (
            True,
            "UNAUTHENTICATED DEV MODE: Simulated webhook accepted because DEV_SIMULATED_WEBHOOKS_ENABLED=True. "
            "Production Razorpay HMAC verification pending integration phase."
        )

    return (
        False,
        "SECURITY ERROR: Real Razorpay webhook signature verification is not yet implemented, "
        "and DEV_SIMULATED_WEBHOOKS_ENABLED is False."
    )
