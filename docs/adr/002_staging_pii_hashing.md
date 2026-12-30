# ADR 002: Salted SHA-256 PII hashing at the staging boundary

- Status: Accepted
- Date: 2026-12-19
- Owners: Data Privacy, Analytics Engineering

## Context

The pipeline ingests customer names, emails, phone numbers, national IDs, and
account numbers. Kenya's Data Protection Act, 2019 requires data minimisation,
purpose limitation, and appropriate technical safeguards. Downstream analytics
and financial-crime models do not need raw PII.

## Decision

Hash PII at the staging boundary using salted SHA-256. The salt is generated
with a cryptographic random source, stored in a password manager and GitHub
Actions secret, and injected into the dbt-duckdb connection through a Python
UDF. The salt is never committed, never written into SQL, and never published
in dbt docs.

Raw PII is confined to the restricted raw layer. Staging, intermediate, and
mart models receive only pseudonymous hashes.

## Consequences

Positive:

- Analytics and AML models can join on stable pseudonymous keys without
  exposing raw identifiers.
- Staging becomes the control point for data minimisation.
- The salt can be rotated with a versioned rehash plan.

Negative:

- Hashing is pseudonymisation, not anonymisation. Hashed identifiers can still
  be personal data and remain in scope for access control and retention.
- Salt loss or rotation requires a controlled rehash.
- The raw landing zone still requires strict access control.

## Guardrails

- `PII_SALT` must be at least 32 random bytes and stored in a password manager.
- CI injects `PII_SALT` from GitHub Actions secrets.
- Raw CSV and DuckDB files are git-ignored and permission-restricted.
- No raw PII is allowed in dbt docs, CI logs, or GitHub Pages artifacts.