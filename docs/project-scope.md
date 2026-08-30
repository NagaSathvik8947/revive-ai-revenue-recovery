# REVIVE — Project Scope & Metrics

**Document Version:** 0.1 / Draft  
**Status:** Initial Scope Definition  

---

## Target Audience & Primary User

**Primary User:** Razorpay Merchants and Revenue Operations (RevOps) Teams.  
REVIVE is designed to assist merchants in managing and recovering failed transactions without manual intervention, while providing full visibility into recovery performance.

---

## Initial Recovery Scenarios

REVIVE focuses on three core revenue loss scenarios during initial development:

1. **Failed One-Time Payments:** Handling immediate transaction failures caused by transient network glitches, soft declines, or user drop-offs.
2. **Failed Recurring / Subscription Payments:** Handling scheduled billing failures, expired card details, or authorization issues in subscription workflows.
3. **Recovery via Approved Mechanisms:** Triggering authorized, policy-compliant recovery mechanisms such as generating targeted Razorpay Payment Links or structured retry scheduling.

---

## System Metrics

### Primary Metric

- **Incremental Revenue Recovered:** Total financial value successfully recovered through REVIVE interventions that would otherwise have resulted in churn or lost revenue.

### Additional Planned Metrics

- **Revenue at Risk:** Total monetary value associated with identified payment failures.
- **Recovery Rate:** Percentage of total failed revenue successfully recovered.
- **Intervention Precision:** Accuracy of AI recommendations resulting in successful recovery without user friction.
- **Unnecessary Intervention Rate:** Frequency of unnecessary actions taken on transactions that would have auto-recovered naturally.
- **Escalation Rate:** Proportion of complex or high-value payment failures escalated to human RevOps teams.
- **Policy Violations:** Count of proposed actions rejected by the Policy Engine.
- **Duplicate Actions:** Count of repeated or redundant financial actions attempted on a single transaction.
- **Decision/Action Latency:** Time taken from payment failure ingestion to recovery action execution.

---

## Safety Targets

> [!IMPORTANT]
> The metrics below represent **design safety targets** for system validation and policy enforcement. They are **NOT** current empirical or measured benchmark results.

- **Zero Duplicate Financial Actions:** Guaranteeing no duplicate payment requests, charges, or links are generated for a single failure event.
- **Zero Policy Violations by Executor:** Ensuring the execution layer never executes an action that violates deterministic business rules or system constraints.
