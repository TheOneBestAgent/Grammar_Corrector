# Master Project Guide — Open-Source AI Book Proofreading System

Metadata:
- Project Title: Open-Source AI Book Proofreading System
- Doc ID: PRJ-0001
- Version: 0.1.0
- Status: Draft
- Owners: darvondoom / eng-team (assumed)
- Date: 2025-11-03
- Revision History:
  - 0.1.0 — 2025-11-03 — Initial draft

Executive Summary
A compact self-hosted system to proofread long-form English (books, manuscripts) offline, produce meaning-preserving corrections, and adapt to author style via feedback-driven fine-tuning.

Objectives & Success Metrics (OKRs/KPIs)
- O1: Accurate corrections preserving meaning
  - KPI: Precision@corrections ≥ 90% on benchmark samples
- O2: User-driven adaptation
  - KPI: Model acceptance rate of suggested edits ≥ 75% after 4 weeks
- O3: Offline/self-hosted operation
  - KPI: All core components runnable without external APIs

Scope
- In-Scope:
  - Local grammar correction pipeline (T5/GECToR)
  - Semantic similarity guard
  - Feedback DB + retraining loop
  - CLI and lightweight GUI (Gradio)
  - Dockerized reproducible environment
- Out-of-Scope:
  - Cloud-hosted multi-tenant SaaS features
  - Paid third-party API integration by default

Personas & JTBD
- Persona: Solo Author — Wants fast, offline proofreading that preserves voice.
- Persona: Academic Editor — Needs high-accuracy corrections and audit trail.

High-Level Solution Overview
- Pipeline: Preprocess → Correction Model → Semantic Validator → Present suggestions → Log feedback → Optional retrain.
- Components: text-preprocessor, model-inference, semantic-validator, feedback-store, trainer, CLI/GUI, orchestration.

Top 10 Risks & Mitigations
1. Model changes meaning (H) — Mitigation: semantic-similarity threshold + manual review flag.
2. Insufficient accepted feedback for fine-tuning (M) — Mitigation: seed datasets + synthetic augmentations.
3. Large model resource requirements (H) — Mitigation: support quantized/distilled models; provide CPU fallback.
4. Data leakage / PII in books (H) — Mitigation: local-only default, encrypt DB at rest optional.
5. Overfitting to limited user edits (M) — Mitigation: validation hold-out and early stopping.
6. User trust/acceptance low (M) — Mitigation: transparent diffs, undo, acceptance metrics.
7. Dependency licensing conflicts (M) — Mitigation: prefer permissive OSS; document licenses.
8. Retraining safety bugs (M) — Mitigation: staging retrain and verification tests.
9. Long inference latency on large books (M) — Mitigation: chunking, batching, progress indicators.
10. Inadequate tests (M) — Mitigation: define test coverage, CI checks, critical path SLOs.

Timeline & Milestones (phase gates)
- MS-0001 (Week 1): Project setup, requirements, repo scaffold
- MS-0002 (Weeks 2–3): Core pipeline: preprocessor + model inference + CLI
- MS-0003 (Week 4): Semantic validator + feedback DB + basic GUI
- MS-0004 (Weeks 5–6): Retraining loop, automation, Docker + CI
- MS-0005 (Week 7): Test, docs, release candidate

Links to subdocs
- PRD: [`PRD — Product Requirements`](prd/PRD - Product Requirements.md:1)
- Tech Spec: [`Tech Spec`](tech/Technical_Spec.md:1)
- Shard Backlog (YAML/CSV): [`shards/shard_backlog.yaml`](shards/shard_backlog.yaml:1)
- Test Plan: [`tests/Test_Plan.md`](tests/Test_Plan.md:1)
- Analytics Plan: [`analytics/Analytics_Plan.md`](analytics/Analytics_Plan.md:1)
- Security & Compliance: [`security/Security_Compliance.md`](security/Security_Compliance.md:1)
- Launch Plan: [`launch/Launch_Plan.md`](launch/Launch_Plan.md:1)
- Decision Log: [`decisions/Decision_Log.md`](decisions/Decision_Log.md:1)

Assumptions
- ASSUMPTION: User prefers Python implementation and local execution.
- ASSUMPTION: Target machines have at least 8GB RAM; GPUs optional.
- ASSUMPTION: Initial model is T5-based `prithivida/grammar_error_correcter_v1` (can swap).
- ASSUMPTION: Owner will run retraining manually or via scheduled job.

Next steps (short)
1. Create PRD (PRD-0001) and Tech Spec (TS-0001).
2. Scaffold repository and CI.
3. Implement SH-0001..SH-0004 for MVP pipeline and CLI.

Approvals / Sign-off
- Prepared by: Kilo Code (automated)
- Owner sign-off: ______________________

End of document