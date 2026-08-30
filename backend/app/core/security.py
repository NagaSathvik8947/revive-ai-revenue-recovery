import hmac
import hashlib
from typing import Tuple, Optional
from app.core.config import settings


def verify_razorpay_signature(
    payload_body: bytes,
    signature: Optional[str],
    secret: Optional[str] = None
) -> Tuple[bool, str]:
    """
    Verifies Razorpay webhook HMAC-SHA256 signature using the RAW request body.

    Args:
        payload_body: Raw unparsed bytes of the HTTP request body.
        signature: Value of X-Razorpay-Signature header.
        secret: Razorpay webhook secret string (defaults to settings.RAZORPAY_WEBHOOK_SECRET).

    Returns:
        Tuple[bool, str]: (is_valid, status_message)
    """
    webhook_secret = secret or settings.RAZORPAY_WEBHOOK_SECRET

    if not webhook_secret:
        # If no secret is configured, allow dev simulated mode ONLY if explicitly enabled
        if settings.DEV_SIMULATED_WEBHOOKS_ENABLED:
            return (
                True,
                "DEV MODE: RAZORPAY_WEBHOOK_SECRET not configured. Unauthenticated request permitted."
            )
        return False, "Configuration error: RAZORPAY_WEBHOOK_SECRET is not configured."

    if not signature:
        return False, "Missing X-Razorpay-Signature header."

    # Generate expected HMAC SHA256 signature over raw payload bytes
    expected_signature = hmac.new(
        key=webhook_secret.encode("utf-8"),
        msg=payload_body,
        digestmod=hashlib.sha256
    ).hexdigest()

    # Perform constant-time comparison to prevent timing attacks
    if hmac.compare_digest(expected_signature, signature):
        return True, "Signature valid."

    return False, "Invalid Razorpay webhook signature."
