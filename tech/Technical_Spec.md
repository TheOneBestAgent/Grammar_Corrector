# Technical Specification — Open-Source AI Book Proofreading System

Metadata:
- Doc ID: TS-0001
- Version: 0.1.0
- Status: Draft
- Owners: darvondoom / eng-team
- Date: 2025-11-03

Overview & Design Goals
- Build a modular, local-first proofreading system that corrects grammar while preserving meaning and learns from user feedback.
- Design goals: safety (meaning preservation), offline-first, extensibility, reproducibility.

Architecture (High level)
- Inference pipeline: Text Pre-Processor → Correction Model → Semantic Validator → Suggestion Aggregator → UI/CLI → Feedback Store → Trainer.
- Deployment: single-machine Docker container or native Python venv.

Component List (ID — purpose)
- COMP-001: text-preprocessor — normalize, sentence-split, tokenize (uses [`spacy`](https://spacy.io) / [`nltk`](https://www.nltk.org))
- COMP-002: model-inference — wraps T5/GECToR model for batched inference
- COMP-003: semantic-validator — sentence embeddings and cosine similarity (uses `sentence-transformers`)
- COMP-004: feedback-store — SQLite database for user actions
- COMP-005: trainer — prepares datasets and runs fine-tuning with Hugging Face Trainer
- COMP-006: cli — [`proofread.py`](proofread.py:1) command-line interface
- COMP-007: gui — Gradio-based review UI
- COMP-008: orchestration — retrain scheduler, Dockerfile

Detailed Flows
- Inference flow:
  1. Load input text; split into paragraphs and sentences.
  2. Preprocess sentences (normalize whitespace, fix encoding).
  3. Batch sentences and call model-inference; collect suggestions.
  4. For each suggestion compute similarity via semantic-validator.
  5. If similarity >= threshold (default 0.85) mark as auto-apply candidate; else flag for review.
  6. Present diffs to user; log actions to feedback-store.

Data Model
- feedback table (SQLite)
  - id INTEGER PRIMARY KEY
  - timestamp TEXT
  - user TEXT
  - original TEXT
  - correction TEXT
  - accepted INTEGER (0/1)
  - similarity REAL
  - source TEXT (cli|gui|batch)
- model_store table (optional)
  - id, version, path, created_at, metrics JSON

APIs (local)
1) CLI: [`proofread.py`](proofread.py:1)
   - Args: --input, --export, --model, --batch-size
   - Outputs: corrected file, corrections log JSON
2) Optional local HTTP API (Flask/FastAPI) for GUI integration
   - POST /v1/proofread {text, model} → {suggestions, similarity}
   - POST /v1/feedback {original, correction, action, user, similarity}

Model & Training
- Base model: T5-based `prithivida/grammar_error_correcter_v1` or equivalent.
- Support for distilled/quantized models for CPU inference.
- Training loop:
  - Prepare dataset from accepted feedback: input_text, target_text
  - Holdout 10% for validation; use early stopping
  - Safe deploy: train artifact validated on held-out validation and sample checks before promotion

Reliability & Performance
- SLIs: inference latency (median), throughput (sentences/sec), retrain success rate.
- SLOs: median sentence inference < 200ms on GPU; <1s on quantized CPU (best-effort).
- Capacity planning: recommend GPU for large books; batching and async I/O for throughput.

Security & Privacy
- Default: local-only, no outbound network calls.
- DB stored under project directory; optional AES encryption for feedback DB.
- Secrets (if any) stored via local env vars; recommend not to enable cloud sync by default.
- PII: mark content as sensitive; provide clear doc for data handling.

Observability
- Logs: structured JSON lines with fields {timestamp, component, level, message, metadata}
- Metrics: expose Prometheus-compatible /metrics if requested (in Docker mode)
- Alerts: local log file rotation and error-level alerts via console or optional notification hooks

DevEx & Delivery
- Repo structure:
  - [`src/`](src/:1) — core modules (preprocessor, inference, validator, trainer)
  - [`cli/`](cli/:1) — CLI entry points like [`proofread.py`](proofread.py:1)
  - [`gui/`](gui/:1) — Gradio UI
  - [`tests/`](tests/:1) — unit and integration tests
  - [`Dockerfile`](Dockerfile:1), [`requirements.txt`](requirements.txt:1)
- Code standards: Python 3.10+, type hints, black, flake8
- CI: GitHub Actions for lint, tests, build Docker

Testing Strategy
- Unit tests: preprocessing, similarity computation, DB CRUD
- Integration tests: end-to-end pipeline on sample text (small book excerpt)
- E2E tests: CLI run producing expected corrections file
- Regression dataset: small gold-standard corrections set (JFLEG/BEA samples anonymized)

Alternatives Considered
- GECToR: specialized GEC model (pros: accuracy; cons: integration complexity)
- Rule-based (LanguageTool): fast but lower fluency corrections
- Cloud APIs: higher quality but breaks offline-first requirement

Risks & Mitigations (short)
- RISK-001: Meaning drift — mitigations: semantic threshold, human review gate
- RISK-002: Low retrain data — mitigations: bootstrap with public datasets & synthetic augmentations
- RISK-003: Large model footprint — mitigations: support quantized/distilled models

Operational Runbooks (brief)
- Start local server: `python cli/proofread.py --input sample.txt` (see [`proofread.py`](proofread.py:1))
- Run retrain (manual): `python trainer/run_retrain.py --checkpoint ./models/current`
- Backup DB: copy `proofreader.db` to `proofreader.db.bak`

Open Questions
- Q1: Default similarity threshold — recommend 0.85 (configurable)
- Q2: Minimum accepted samples before retrain — recommend 50
- Q3: Add optional cloud-sync for backups? (requires privacy controls)

Appendix / References
- Plan doc: [`plan for grammar correction.md`](plan for grammar correction.md:1)
- PRD: [`PRD — Product Requirements`](prd/PRD - Product Requirements.md:1)

End of Tech Spec