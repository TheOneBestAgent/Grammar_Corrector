# Security, Privacy & Compliance — Open-Source AI Book Proofreading System

Doc ID: SEC-0001  
Version: 0.1.0  
Date: 2025-11-03  
Owner: eng-team / security

Overview
This document defines security, privacy, and compliance controls for a local-first AI proofreading system. Primary goal: keep user manuscript content private by default while enabling safe optional features (exports, cloud-sync) under strict controls.

Key Principles
- Default local-only operation (no outbound network).
- Minimize retention of raw text in analytics; store hashes where possible.
- Provide user controls: export, purge, opt-in for cloud sync.
- Defensive defaults: encrypted DB option, secure file permissions, least-privilege.

Data Classification
- RAW_CONTENT (High) — full manuscript text, sentences, user edits. Default storage: local SQLite (sensitive).
- METADATA (Medium) — timestamps, suggestion actions, similarity scores, file names.
- MODELS & ARTIFACTS (Medium) — model checkpoints, metrics.
- LOGS (Low-Medium) — structured logs; avoid raw content.

Controls & Recommendations
- Database
  - Default: SQLite file `proofreader.db` stored in project directory.
  - Option: AES-256 file encryption using user-provided password (recommended for shared machines).
  - Backups: store under user control; include rotation and retention policy.
  - Access: file system permissions to restrict access (600).

- Local Network & Telemetry
  - No external network calls by default.
  - If user enables cloud-sync/export, require explicit consent and show what will be uploaded.
  - Use TLS (HTTPS) and strict certificate validation for any outbound transfer.

- Secrets & Credentials
  - No embedded secrets in repo.
  - Use environment variables for optional credentials (e.g., for user-configured cloud targets).
  - Recommend tools like `git-crypt` or OS keyrings for local secret storage when needed.

- Encryption
  - At-rest: optional DB encryption; encrypt exported artifacts when requested.
  - In-transit: TLS for uploads; require user configuration.

- Access Control & Audit
  - Single-user local model by default. For shared setups, recommend OS-level user accounts.
  - Audit: store minimal action logs (timestamp, action, suggestion_id) and allow purge.
  - Offer an "export audit" function for transparency.

- Model Promotion & Safety
  - Staging validation before promoting retrained models (holdout validation, regression checks).
  - Keep retrain artifacts and validation metrics with the model metadata (see `tech/Technical_Spec.md`:1).

Privacy Features
- Sentence hashing: store SHA256 of sentences in analytics and event logs instead of raw text.
- Redaction: GUI/CLI must warn if user is about to export raw text.
- Delete-on-request: provide command to delete all stored feedback and logs (with confirmation).

Regulatory Considerations
- GDPR/CCPA-style guidance:
  - Data subject controls: provide export and deletion mechanisms.
  - Data minimization: default to storing minimal necessary properties and hashed identifiers.
  - Data transfer: require explicit opt-in for cloud transfer and provide legal notices.

Compliance Checks & Testing
- Include security linting in CI (e.g., bandit for Python) and dependency license checks.
- Add a scheduled security review checklist before major releases: dependency audit, DB encryption test, network call audit.

Incident Response (local guidance)
- If DB corruption or suspected exfiltration:
  - Isolate the machine (network off).
  - Backup current DB file (read-only copy).
  - Inspect logs for suspicious endpoints.
  - Restore from last known good backup.
  - Notify owner and document actions in Decision Log: [`decisions/Decision_Log.md`](decisions/Decision_Log.md:1)

Assumptions
- ASSUMPTION: Default deployment is single-user local machine.
- ASSUMPTION: Users will enable encryption/cloud features explicitly.

References
- PRD: [`prd/PRD - Product Requirements.md`](prd/PRD - Product Requirements.md:1)  
- Tech Spec: [`tech/Technical_Spec.md`](tech/Technical_Spec.md:1)  
- Analytics Plan: [`analytics/Analytics_Plan.md`](analytics/Analytics_Plan.md:1)

End of Security & Compliance