# ADR 001: Deterministic SQL over black-box ML for AML detection

- Status: Accepted
- Date: 2026-12-19
- Owners: Risk Analytics, Financial Crime Engineering

## Context

CBK and FRC supervisory reviews require alert logic that can be reproduced,
explained, and defended. A black-box model that changes silently or cannot be
replayed is difficult to audit, difficult to challenge, and can generate high
false-positive volumes without a clear rule-level explanation.

## Decision

Implement AML detection and corridor monitoring as versioned dbt SQL models.
Use window functions for velocity, structuring, and peer-baseline logic. Every
rule must have:

1. A named owner.
2. A version-controlled SQL definition.
3. A documented business rationale.
4. Schema or singular tests for known control failures.
5. A deterministic output that can be re-run against the same inputs.

## Consequences

Positive:

- Every alert is traceable to a specific SQL rule and input snapshot.
- Reviewers can inspect the exact logic without reverse-engineering a model.
- False positives can be tuned by rule and segment rather than by retraining.
- CI can test rule behaviour and catch accidental logic regressions.

Negative:

- Rules require ongoing governance and periodic review.
- Deterministic logic is less adaptive than a trained model.
- Rule sprawl must be controlled through ownership and review.

## Guardrails

- No rule reaches production without a test and an owner.
- Rule changes require pull request review.
- Production alerts must retain the rule version and input cut-off.