# Product Requirements Document — Open-Source AI Book Proofreading System

Metadata:
- Doc ID: PRD-0001
- Version: 0.1.0
- Status: Draft
- Owners: darvondoom / eng-team
- Date: 2025-11-03

Problem Statement & Context
The goal is to build a local, self-hosted system that proofs long-form English text (books, manuscripts), corrects grammar while preserving meaning, and adapts to user style via feedback-driven fine-tuning.

Goals / Non-Goals
Goals:
- G1: Provide high-accuracy grammar and fluency corrections with minimal semantic drift.
- G2: Support offline/self-hosted operation.
- G3: Capture user feedback and use accepted edits to fine-tune the model.
- G4: Provide CLI and lightweight GUI for review and feedback.
Non-Goals:
- NG1: Enterprise multi-tenant cloud service (out of scope).
- NG2: Automated publication formatting or layout editing.

Users & Personas
- USR-01 Solo Author: needs quick, offline proofreading while preserving voice.
- USR-02 Academic Editor: needs audit trail, batch processing, high accuracy.
- USR-03 Beta Tester: evaluates model behavior and provides feedback for retraining.

Use Cases & User Journeys
Use Case 1 — Single-file proofreading (CLI)
1. User runs CLI on input file.
2. System outputs corrected file and a corrections log.
3. User reviews and accepts/rejects suggestions.

Use Case 2 — Interactive review (GUI/Gradio)
1. User opens GUI and loads manuscript or paste text.
2. System shows side-by-side original and suggested correction with diffs.
3. User accepts, rejects, or edits suggestions; actions logged.

Use Case 3 — Retraining loop
1. Accepted edits accumulate in feedback DB.
2. Scheduled retrain uses accepted edits with augmentation and validation.
3. New weights are reviewed and promoted to local model store.

User Stories (example)
- US-001: As an Author, I want the system to correct grammar while preserving meaning so I can maintain my voice.
- US-002: As an Editor, I want to review and accept/reject each correction so there is an audit trail.
- US-003: As a Maintainer, I want to run retraining periodically on accepted edits so the model adapts.

Functional Requirements (FR-###)
FR-001: Grammar Correction Inference (P0)
- Rationale: Core functionality.
- Acceptance Criteria (Gherkin):
  Given a plain-text input
  When the user runs the correction pipeline
  Then the system returns a corrected output with per-sentence suggestions

FR-002: Semantic Validation (P0)
- Rationale: Prevent meaning drift.
- Acceptance Criteria (Gherkin):
  Given original and corrected sentences
  When similarity < 0.85
  Then the sentence is flagged for manual review and not auto-applied

FR-003: Feedback Logging (P0)
- Rationale: Capture accepted edits for learning.
- Acceptance Criteria (Gherkin):
  Given a user accepts or rejects a suggestion
  When action occurs
  Then an entry is stored in feedback DB with metadata (timestamp, user, original, correction, accepted, similarity)

FR-004: Retraining Preparation (P1)
- Rationale: Turn feedback into training samples.
- Acceptance Criteria (Gherkin):
  Given feedback DB has ≥ 10 accepted edits
  When retrain job runs
  Then a Dataset is prepared with input_text and target_text and validation split

FR-005: CLI (P0)
- Rationale: Fast offline usage.
- Acceptance Criteria (Gherkin):
  Given an input file path
  When user runs `proofread.py --input file --export out`
  Then a corrected file is written and a corrections log created

FR-006: GUI for Review (P1)
- Rationale: Author-friendly review UX.
- Acceptance Criteria (Gherkin):
  Given loaded text in GUI
  When user performs accept/reject/edit
  Then UI updates and feedback is logged to DB

Non-Functional Requirements (NFR-###)
NFR-001 Performance
- Target: Process 1,000 words per minute on a modern GPU; provide CPU fallback with best-effort performance.

NFR-002 Reliability
- Target: Pipeline success rate ≥ 99% for standard inputs; retrain jobs must validate before replacing model.

NFR-003 Security & Privacy
- Target: Default local-only operation; optional DB encryption at rest; no outbound network calls unless explicitly enabled.

NFR-004 Observability
- Target: Logs for inference time, failures, retrain metrics; expose simple dashboard or log files.

NFR-005 Maintainability
- Target: Modular code, tests for critical paths, CI linting.

NFR-006 Internationalization
- Target: English (en-US) primary; design to add locales later.

Data & Analytics Requirements
Events:
- proofread_run: {file, sentences_processed, duration}
- suggestion_shown: {sentence_id, original, suggestion}
- suggestion_action: {action: accept|reject|edit, user_id, similarity}
- retrain_run: {samples_used, duration, val_loss}
Data ownership: local owner (user)
PII: Book content may contain PII; classify as sensitive and keep local-only by default.

Dependencies, Constraints, Assumptions
- Dependencies: transformers, torch, sentence-transformers, datasets, nltk, spacy, sqlite3
- Constraint: Must run locally; large models optional.
- ASSUMPTION: Target environment has Python 3.10+ and pip.
- ASSUMPTION: GPU optional; quantized CPU models supported later.

Edge Cases & Error States
- Long sentences exceeding token limit: truncate and flag.
- Low semantic similarity corrections: flag for manual review.
- Feedback DB corruption: create backup on write failure and alert user.
- Conflicting user edits: store latest action with versioning.

Success Metrics & Guardrails
- Correction precision ≥ 90% on selected benchmark within 1 month.
- Model acceptance rate (user accepts suggestions) ≥ 75% after 4 weeks.
- No inadvertent external data exfiltration by default.

Open Questions
- Q1: Preferred default similarity threshold? (0.85 recommended)
- Q2: Acceptable minimum feedback samples before retrain? (default 50)
- Q3: Will users want cloud-sync of models or pure local only?

Appendix
- Glossary: GEC = Grammar Error Correction; MDE = Minimum Detectable Effect.
- References: plan document: [`plan for grammar correction.md`](plan for grammar correction.md:1)

ASSUMPTIONS
- ASSUMPTION: Use T5-based grammar model initially.
- ASSUMPTION: User will run retrains manually or via scheduled job.

End of PRD