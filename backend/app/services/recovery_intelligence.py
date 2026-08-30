from typing import Tuple, Optional, Dict, Any
from app.models.payment_event import PaymentEvent
from app.schemas.intelligence import RecoveryDecision, DiagnosisCategory, RecoveryAction
from app.services.llm_provider import LLMProvider, DirectLLMProvider


class DeterministicRulesEngine:
    """High-precision deterministic rule mappings for known payment failure codes."""

    @staticmethod
    def match_rule(event: PaymentEvent) -> Optional[RecoveryDecision]:
        code = (event.failure_code or "").upper()
        reason = (event.failure_reason or "").upper()
        method = (event.payment_method or "").upper()

        if "EXPIRED" in code or "EXPIRED" in reason:
            return RecoveryDecision(
                diagnosis_category=DiagnosisCategory.EXPIRED_INSTRUMENT,
                diagnosis_summary="Payment failed due to an expired card or revoked billing instrument.",
                recommended_action=RecoveryAction.REQUEST_ALTERNATE_PAYMENT_METHOD,
                confidence=0.95,
                reasoning_summary="Expired instruments cannot be retried directly. Customer must provide a valid payment method.",
                requires_human_review=False
            )

        if "INSUFFICIENT" in code or "INSUFFICIENT" in reason or "LOW_BALANCE" in code:
            return RecoveryDecision(
                diagnosis_category=DiagnosisCategory.INSUFFICIENT_FUNDS,
                diagnosis_summary="Transient failure due to insufficient customer balance or daily spending limit.",
                recommended_action=RecoveryAction.WAIT_AND_RETRY,
                confidence=0.90,
                reasoning_summary="Soft decline due to balance limit. Scheduling a delayed retry allows customer balance replenishment.",
                requires_human_review=False
            )

        if "AUTH" in code or "3DS" in reason or "OTP" in reason or "AUTHENTICATION" in code:
            return RecoveryDecision(
                diagnosis_category=DiagnosisCategory.AUTHENTICATION_FAILURE,
                diagnosis_summary="Payment failed during 3DS OTP authentication or customer authorization window.",
                recommended_action=RecoveryAction.SEND_PAYMENT_LINK,
                confidence=0.88,
                reasoning_summary="Authentication drop-outs resolve best via a targeted Razorpay Payment Link allowing fresh customer authorization.",
                requires_human_review=False
            )

        if "GATEWAY" in code or "SERVER" in code or "TIMED_OUT" in reason or "NETWORK" in code:
            return RecoveryDecision(
                diagnosis_category=DiagnosisCategory.NETWORK_OR_GATEWAY_FAILURE,
                diagnosis_summary="Transient network or payment gateway error between Razorpay and issuing bank.",
                recommended_action=RecoveryAction.WAIT_AND_RETRY,
                confidence=0.85,
                reasoning_summary="Gateway downtime is temporary. System will retry transaction after a short cooldown.",
                requires_human_review=False
            )

        if "CANCELLED" in code or "CANCELLED" in reason or "DROPPED" in reason:
            return RecoveryDecision(
                diagnosis_category=DiagnosisCategory.CUSTOMER_ACTION_REQUIRED,
                diagnosis_summary="Customer explicitly cancelled or exited the payment interface.",
                recommended_action=RecoveryAction.SEND_PAYMENT_LINK,
                confidence=0.85,
                reasoning_summary="Sending an interactive payment link re-engages the customer to complete the checkout.",
                requires_human_review=False
            )

        return None


class DeterministicFallbackEngine:
    """Safe fallback engine guaranteeing decision generation when LLM is unavailable or fails."""

    @staticmethod
    def generate_fallback_decision(event: PaymentEvent, fallback_reason: str = "Default fallback") -> RecoveryDecision:
        # Attempt deterministic rule match first
        rule_decision = DeterministicRulesEngine.match_rule(event)
        if rule_decision:
            return rule_decision

        # Default safe fallback decision
        return RecoveryDecision(
            diagnosis_category=DiagnosisCategory.UNKNOWN,
            diagnosis_summary=f"Unconfirmed payment failure mode ({event.failure_code or 'UNKNOWN'}).",
            recommended_action=RecoveryAction.ESCALATE_FOR_REVIEW,
            confidence=0.50,
            reasoning_summary=f"Fallback applied due to ambiguous failure code or LLM unavailability ({fallback_reason}). Escalated for RevOps review.",
            requires_human_review=True
        )


class RecoveryIntelligenceService:
    """
    Hybrid Intelligence Orchestrator.
    
    Combines deterministic rules, LLM provider reasoning, and safe fallback guarantees.
    """

    @staticmethod
    def diagnose_and_recommend(
        payment_event: PaymentEvent,
        llm_provider: Optional[LLMProvider] = None
    ) -> Tuple[RecoveryDecision, str]:
        """
        Diagnoses payment failure and recommends a recovery action strategy.

        Returns:
            Tuple[RecoveryDecision, str]: (decision_object, actor_type)
            actor_type is one of: "DETERMINISTIC_RULES", "AI", "SYSTEM_FALLBACK"
        """
        # Step 1: Check Deterministic Rules Engine first for high-confidence direct matches
        rule_decision = DeterministicRulesEngine.match_rule(payment_event)
        if rule_decision and rule_decision.confidence >= 0.85:
            return rule_decision, "DETERMINISTIC_RULES"

        # Step 2: Invoke LLM Provider for contextual reasoning if available
        try:
            provider = llm_provider or DirectLLMProvider()
            telemetry = {
                "event_type": payment_event.event_type,
                "payment_id": payment_event.payment_id,
                "payment_method": payment_event.payment_method,
                "amount_paise": payment_event.amount_paise,
                "currency": payment_event.currency,
                "failure_code": payment_event.failure_code,
                "failure_reason": payment_event.failure_reason
            }
            ai_decision = provider.generate_recovery_decision(telemetry)

            # Enforce low confidence rule
            if ai_decision.confidence < 0.70:
                ai_decision.requires_human_review = True

            return ai_decision, "AI"

        except Exception as err:
            # Step 3: Execute safe fallback if LLM is unconfigured, offline, or returns invalid response
            fallback_decision = DeterministicFallbackEngine.generate_fallback_decision(
                event=payment_event,
                fallback_reason=str(err)
            )
            return fallback_decision, "SYSTEM_FALLBACK"
