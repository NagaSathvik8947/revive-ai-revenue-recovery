from app.schemas.webhook import NormalizedPaymentEvent


class RecoveryDetector:
    """
    Deterministic rule-based recovery detection engine.
    
    Evaluates normalized payment events against business rules to identify
    revenue at risk requiring recovery intervention.
    """

    @staticmethod
    def should_create_recovery_case(event: NormalizedPaymentEvent) -> bool:
        """
        Determines whether a payment event represents revenue at risk needing recovery.
        
        Rule 1 (Deterministic):
        - Event type is 'payment.failed'
        - Amount at risk is positive (amount_paise > 0)
        """
        is_failed = event.event_type.lower() == "payment.failed" or event.payment_status.lower() == "failed"
        has_positive_amount = event.amount_paise > 0
        
        return is_failed and has_positive_amount
