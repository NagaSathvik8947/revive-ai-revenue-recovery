# Architecture Decision Log (ADR)

**Project:** REVIVE — Autonomous Revenue Recovery Intelligence  
**Status:** Active  

---

## ADR-001: Separation of AI Reasoning and Financial Execution

- **Status:** Accepted  
- **Decision:** AI models must not directly execute unrestricted financial actions. AI components are restricted to analyzing failure telemetry and recommending recovery strategies.  
- **Context & Rationale:** Probabilistic models (LLMs) can produce non-deterministic or incorrect outputs (hallucinations). Direct execution of financial operations by an AI model introduces severe compliance, financial, and operational risks. All recommendations must pass through a deterministic policy layer before execution.

---

## ADR-002: Deterministic Policy Enforcement and Financial Calculations

- **Status:** Accepted  
- **Decision:** Financial calculations, rate limits, retry rules, and policy validation must be strictly deterministic and written in standard application code.  
- **Context & Rationale:** Revenue calculations, idempotency checks, and business rules require 100% precision, auditability, and predictability. Deterministic policy enforcement ensures safety targets (such as zero duplicate actions and zero policy violations) can be mathematically and logically guaranteed.

---

## ADR-003: Development Integration via Razorpay Test Mode

- **Status:** Accepted  
- **Decision:** All Razorpay API calls, payment link creations, and webhook events during initial development and testing must strictly use Razorpay Test Mode.  
- **Context & Rationale:** Using Test Mode prevents accidental real-money transactions, enables safe simulation of diverse failure scenarios (e.g. card declines, expired authorizations), and provides an isolated sandbox for testing recovery workflows safely.

---

## ADR-004: Idempotent Webhook and Event Processing

- **Status:** Accepted  
- **Decision:** Webhook processing and recovery execution mechanisms must eventually support full idempotency using unique transaction and event keys.  
- **Context & Rationale:** Webhooks are delivered with at-least-once guarantees and network retries can cause duplicate webhook deliveries. Idempotent processing guarantees that duplicate webhook events will never trigger multiple recovery actions or duplicate financial link generations.

---

## ADR-005: Baseline-Driven Empirical Evaluation

- **Status:** Accepted  
- **Decision:** REVIVE must be evaluated against simple, non-AI baseline strategies (e.g., immediate generic retry, fixed-schedule retries) using quantitative datasets.  
- **Context & Rationale:** To demonstrate genuine value in the AI Revenue Recovery track, REVIVE's performance must be proved empirically. Comparing REVIVE against non-AI baselines ensures that any claimed incremental revenue recovery is statistically validated rather than assumed.

---

## ADR-006: Justified Architectural Complexity

- **Status:** Accepted  
- **Decision:** Every architectural component, service, and abstraction must be strictly justified. Unnecessary AI agents or artificial multi-agent frameworks must not be added merely to label the system as "agentic".  
- **Context & Rationale:** Over-engineered architectures create debugging friction, introduce extra failure points, and increase latency. REVIVE prioritizes clean, maintainable, explainable, and production-scalable software engineering over buzzword-driven complexity.
