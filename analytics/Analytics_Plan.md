# Analytics & Experimentation Plan — Open-Source AI Book Proofreading System

Metadata:
- Doc ID: AN-0001
- Version: 0.1.0
- Owners: darvondoom / data
- Date: 2025-11-03

Purpose
A compact analytics plan to instrument user interactions, monitor model quality, and run small local experiments while preserving user privacy.

Event Dictionary
- proofread_run
  - trigger: CLI or GUI run
  - properties: file_name, sentences_processed, duration_seconds, model_version
  - pii_flag: true (content present) → recommend hashing or omitting raw text

- suggestion_shown
  - trigger: when a suggestion is presented to the user
  - properties: suggestion_id, sentence_hash, original_length, suggestion_length, similarity
  - pii_flag: true → use sentence hashes instead of raw content

- suggestion_action
  - trigger: user action (accept|reject|edit)
  - properties: suggestion_id, action, user_id, elapsed_ms, similarity
  - pii_flag: true → store action metadata; avoid raw text unless user opts in

- retrain_run
  - trigger: scheduled or manual retrain
  - properties: samples_used, duration_seconds, val_loss, checkpoint_path
  - pii_flag: false

- model_promotion
  - trigger: promote new model to local store
  - properties: version, validation_metrics, promoted_by
  - pii_flag: false

Storage & Retention
- Default storage: local SQLite feedback DB for event logs and accepted edits.
- Export: provide optional export to CSV/JSON for offline analysis.
- Retention policy: default 180 days for transient action logs; accepted edits retained indefinitely unless user requests deletion.
- ASSUMPTION: analytics remain local by default; no cloud telemetry without explicit opt-in.

Instrumentation Guidance
- Avoid storing raw text in analytics tables. Store sentence_hash (SHA256) and summary properties (length, similarity).
- Use event batching for performance; flush buffer on session end.
- Provide an opt-in flag for outbound analytics; default = false.

Dashboards & Key Metrics
- Acceptance Rate = accepted_actions / total_actions (target ≥ 0.75)
- Suggestions per Run = avg_suggestions_per_run
- Mean Similarity for accepted suggestions (target ≥ 0.9)
- Retrain metrics: validation loss trend, retrain success rate
- Latency: median sentence_inference_ms, p95 latency

Experimentation (A/B) Design
- Example experiment: evaluate base T5 vs distilled model for latency vs acceptance rate.
- Hypothesis: distilled model yields similar acceptance rate while reducing latency by ~30%.
- Treatment: route 50% of eligible runs to distilled model via local feature flag.
- Primary metric: acceptance_rate; secondary metric: latency_ms.
- Minimum Detectable Effect (MDE): 0.05 acceptance_rate with 80% power (local sample size calc recommended).
- Guardrails: stop experiment if acceptance_rate drops more than 0.15 absolute or user complaints exceed threshold.

Privacy & Compliance Notes
- PII classification: manuscript/book content is Sensitive. Keep raw content local and encrypted if enabled.
- Provide user-facing controls: purge feedback, export data, and delete traces.
- If cloud sync is enabled by user, require explicit consent and encrypt data in transit (TLS) and at rest.

Implementation Roadmap
- Phase 1: instrument core events in CLI/GUI and ensure feedback DB captures actions.
- Phase 2: add simple export tools and example Jupyter notebook for analysis.
- Phase 3: optional local Prometheus exporter for operational metrics and dashboard templates.

Ownership & Runbook
- Owner: data / eng-team
- Incident runbook: if analytics DB corrupted, restore from latest backup and invalidate recent metrics; notify owner and users if necessary.

References
- PRD: [`prd/PRD - Product Requirements.md`](prd/PRD - Product Requirements.md:1)
- Tech Spec: [`tech/Technical_Spec.md`](tech/Technical_Spec.md:1)

ASSUMPTIONS
- ASSUMPTION: Analytics remain local by default; cloud export is optional and opt-in.