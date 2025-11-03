# Test & QA Plan — Open-Source AI Book Proofreading System

References:
- Tech Spec: [`tech/Technical_Spec.md`](tech/Technical_Spec.md:1)
- PRD: [`prd/PRD - Product Requirements.md`](prd/PRD - Product Requirements.md:1)
- Shards: [`shards/shard_backlog.md`](shards/shard_backlog.md:1)

Overview
This plan defines testing scope, entry/exit criteria, test matrix, automation strategy, sample datasets and release-blocking rules for PRJ-0001.

Entry Criteria
- Repo scaffold and core modules documented in spec (`tech/Technical_Spec.md`:1).
- Unit tests added for critical modules (preprocessor, validator, DB).
- CI pipeline configured to run tests.

Exit Criteria
- All P0 functional tests green.
- Unit coverage ≥ 80% for critical modules; integration coverage for core pipeline.
- Performance baseline recorded for target environments.
- Retrain safety checks implemented and validated on staging samples.

Test Matrix (features × test types)
- Text Pre-Processor (SH-0001)
  - Unit: normalization, sentence-splitting, edge cases
  - Integration: with model input pipeline
- Grammar Model Inference (SH-0002)
  - Integration: batched inference, CPU/GPU fallbacks
  - Performance: latency/throughput on sample texts
- Semantic Validator (SH-0003)
  - Unit: similarity computation precision & thresholds
  - Regression: false-positive/false-negative checks on gold samples
- Feedback DB & Logger (SH-0004)
  - Unit: schema, migrations, CRUD
  - Integration: write/read under concurrent actions
- Trainer & Retraining (SH-0005)
  - Integration: dataset preparation, trainer run, validation split
  - Safety: model promotion gating tests
- CLI (SH-0006)
  - E2E: run on sample book excerpt, produce corrected file + log
- GUI (SH-0007)
  - Integration: accept/reject flows persist to DB
  - Accessibility: keyboard navigation and readable labels
- Container & CI (SH-0009, SH-0010)
  - Integration: docker build, CI lint/tests

Test Data & Datasets
- Small gold-standard set (50–200 sentence pairs) from public benchmarks (JFLEG/BEA samples, anonymized).
- Synthetic adversarial sentences for edge-case coverage (long tokens, encoding issues).
- User-simulated feedback logs for retrain simulation.

Automation Strategy
- Unit tests: pytest, run in CI on every push.
- Integration/E2E: lightweight sample runs in CI (smoke tests). Full training/inference runs gated to scheduled runners or local dev machines.
- Performance tests: run manually on target hardware; record baselines in `/benchmarks`.
- Test fixtures: provide deterministic seeds and small model checkpoints for CI to avoid heavy downloads.

Quality Gates & Release Blocking Rules
- Block release if:
  - Any P0 FR failing.
  - Retrain safety checks produce regressions on validation set.
  - CI lint or critical security scan fails.
- Non-blocking: minor UI issues, cosmetic docs that do not affect functionality.

Testing Tasks & Owners (example)
- Unit tests for preprocessor — Owner: eng/team — TC-0001
- Integration tests for inference wrapper — Owner: eng/team — TC-0002
- DB migration tests — Owner: eng/team — TC-0004
(See `shards/shard_backlog.md`:1 for shard ↔ test mappings)

Monitoring & Regression
- Capture baseline metrics (inference latency, similarity false-positive rate).
- Maintain a regression test suite that runs on new trainer artifacts before promotion.

Reporting
- CI artifacts: test reports, coverage, and benchmark summaries attached to runs.
- Post-release: summary report with observed acceptance rates and error incidents.

Appendix — Example CI test commands
- Unit: python -m pytest tests/unit
- E2E (smoke): python cli/proofread.py --input tests/data/sample.txt --export tests/output/corrected.txt

End of Test Plan