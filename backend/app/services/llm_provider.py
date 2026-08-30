import json
import os
from typing import Dict, Any, Optional
import httpx
from app.core.config import settings
from app.schemas.intelligence import RecoveryDecision, DiagnosisCategory, RecoveryAction


class LLMProvider:
    """Abstract LLM Provider interface for structured decision generation."""

    def generate_recovery_decision(self, telemetry: Dict[str, Any]) -> RecoveryDecision:
        raise NotImplementedError


class DirectLLMProvider(LLMProvider):
    """
    Direct LLM Provider consuming configured API endpoints (e.g. Gemini / OpenAI / LiteLLM)
    and returning structured Pydantic RecoveryDecision outputs.
    """

    def __init__(self, api_key: Optional[str] = None):
        self.api_key = api_key or os.getenv("LLM_API_KEY") or getattr(settings, "LLM_API_KEY", None)

    def generate_recovery_decision(self, telemetry: Dict[str, Any]) -> RecoveryDecision:
        """
        Generates a structured RecoveryDecision from payment failure telemetry.
        Raises ValueError if API key is missing or response cannot be parsed.
        """
        if not self.api_key:
            raise ValueError("LLM_API_KEY is not configured in environment.")

        # System and user prompt constructing structured decision request
        system_instruction = (
            "You are REVIVE Autonomous Revenue Recovery Intelligence. Analyze the payment failure "
            "telemetry and return a valid JSON object matching this schema:\n"
            "{\n"
            '  "diagnosis_category": "INSUFFICIENT_FUNDS" | "AUTHENTICATION_FAILURE" | "BANK_DECLINE" | '
            '"NETWORK_OR_GATEWAY_FAILURE" | "CUSTOMER_ACTION_REQUIRED" | "EXPIRED_INSTRUMENT" | "UNKNOWN",\n'
            '  "diagnosis_summary": "Concise failure summary",\n'
            '  "recommended_action": "WAIT_AND_RETRY" | "SEND_PAYMENT_LINK" | '
            '"REQUEST_ALTERNATE_PAYMENT_METHOD" | "ESCALATE_FOR_REVIEW" | "NO_ACTION",\n'
            '  "confidence": 0.0 to 1.0,\n'
            '  "reasoning_summary": "Concise justification for action",\n'
            '  "requires_human_review": true/false\n'
            "}"
        )

        prompt = f"Analyze payment failure telemetry:\n{json.dumps(telemetry, indent=2)}"

        # Direct HTTP completion call (Supports OpenAI / Gemini OpenAI-compatible endpoints)
        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json"
        }
        payload = {
            "model": "gpt-4o-mini",
            "messages": [
                {"role": "system", "content": system_instruction},
                {"role": "user", "content": prompt}
            ],
            "response_format": {"type": "json_object"},
            "temperature": 0.1
        }

        try:
            with httpx.Client(timeout=5.0) as client:
                response = client.post(
                    "https://api.openai.com/v1/chat/completions",
                    headers=headers,
                    json=payload
                )
                response.raise_for_status()
                data = response.json()
                content = data["choices"][0]["message"]["content"]
                decision_dict = json.loads(content)
                return RecoveryDecision(**decision_dict)
        except Exception as err:
            raise RuntimeError(f"LLM Provider invocation failed: {str(err)}") from err
