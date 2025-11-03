# Sharded Backlog — Open-Source AI Book Proofreading System

Project: PRJ-0001

## Shard YAML (canonical)

```yaml
- id: SH-0001
  title: "Text Pre-Processor"
  type: feature
  epic: EP-0001
  component: text-preprocessor
  priority: P0
  size: S
  points: 3
  status: planned
  owner: eng/team
  dependencies: []
  start_date: 2025-11-04
  target_end: 2025-11-07
  acceptance_criteria:
    - "Given raw text, When pipeline runs, Then sentences are tokenized and normalized"
  test_cases:
    - id: TC-0001
      type: unit
      description: "Normalize unicode and split sentences"
  DoD:
    - "Code merged with reviews"
    - "Unit tests (>=95% pass)"
    - "Docs updated"
  links:
    spec: tech/Technical_Spec.md:1
    prd: prd/PRD - Product Requirements.md:1
    repo: ""
    design: ""
  notes: "Include normalization, sentence-splitting, basic sanitization"

- id: SH-0002
  title: "Grammar Model Inference Wrapper"
  type: feature
  epic: EP-0001
  component: model-inference
  priority: P0
  size: M
  points: 5
  status: planned
  owner: eng/team
  dependencies: [SH-0001]
  start_date: 2025-11-07
  target_end: 2025-11-14
  acceptance_criteria:
    - "Given sentences, When inference runs, Then corrections are returned per sentence"
  test_cases:
    - id: TC-0002
      type: integration
      description: "Batch inference returns expected format"
  DoD:
    - "Benchmarks recorded"
    - "Model loading fallback for CPU"
  links:
    spec: tech/Technical_Spec.md:1
    prd: prd/PRD - Product Requirements.md:1
    repo: ""
    design: ""
  notes: "Support pluggable model names and quantized variants"

- id: SH-0003
  title: "Semantic Validator"
  type: feature
  epic: EP-0002
  component: semantic-validator
  priority: P0
  size: S
  points: 3
  status: planned
  owner: eng/team
  dependencies: [SH-0002]
  start_date: 2025-11-12
  target_end: 2025-11-16
  acceptance_criteria:
    - "Given original and corrected sentence, When similarity < 0.85, Then flag for manual review"
  test_cases:
    - id: TC-0003
      type: unit
      description: "Compute cosine similarity and threshold behavior"
  DoD:
    - "Similarity metric unit tests"
  links:
    spec: tech/Technical_Spec.md:1
    prd: prd/PRD - Product Requirements.md:1
  notes: "Threshold configurable via config file"

- id: SH-0004
  title: "Feedback DB & Logger"
  type: infra
  epic: EP-0002
  component: feedback-store
  priority: P0
  size: S
  points: 3
  status: planned
  owner: eng/team
  dependencies: []
  start_date: 2025-11-04
  target_end: 2025-11-08
  acceptance_criteria:
    - "Given a user action, When accepted/rejected, Then feedback is persisted with metadata"
  test_cases:
    - id: TC-0004
      type: unit
      description: "DB CRUD and migrations"
  DoD:
    - "DB migration script"
    - "Backup strategy documented"
  links:
    spec: tech/Technical_Spec.md:1
    prd: prd/PRD - Product Requirements.md:1
  notes: "Use SQLite by default; allow optional encryption"

- id: SH-0005
  title: "Retraining Preparation & Trainer Integration"
  type: feature
  epic: EP-0003
  component: trainer
  priority: P1
  size: M
  points: 5
  status: planned
  owner: eng/team
  dependencies: [SH-0004, SH-0002]
  start_date: 2025-11-15
  target_end: 2025-11-28
  acceptance_criteria:
    - "Given ≥ 10 accepted edits, When prepare_dataset runs, Then a HuggingFace Dataset is produced and trainer trains successfully"
  test_cases:
    - id: TC-0005
      type: integration
      description: "Trainer runs on prepared dataset and outputs checkpoints"
  DoD:
    - "Validation split and early stopping implemented"
  links:
    spec: tech/Technical_Spec.md:1
    prd: prd/PRD - Product Requirements.md:1
  notes: "Include safety checks before model promotion"

- id: SH-0006
  title: "CLI: proofread.py"
  type: feature
  epic: EP-0001
  component: cli
  priority: P0
  size: S
  points: 3
  status: planned
  owner: eng/team
  dependencies: [SH-0001, SH-0002, SH-0003, SH-0004]
  start_date: 2025-11-08
  target_end: 2025-11-14
  acceptance_criteria:
    - "Given an input path, When CLI runs, Then corrected file and corrections log are produced"
  test_cases:
    - id: TC-0006
      type: e2e
      description: "End-to-end run on sample book excerpt"
  DoD:
    - "CLI docs and usage examples"
  links:
    spec: tech/Technical_Spec.md:1
    prd: prd/PRD - Product Requirements.md:1

- id: SH-0007
  title: "GUI Prototype (Gradio)"
  type: feature
  epic: EP-0004
  component: gui
  priority: P1
  size: M
  points: 5
  status: planned
  owner: eng/team
  dependencies: [SH-0006, SH-0004]
  start_date: 2025-11-14
  target_end: 2025-11-21
  acceptance_criteria:
    - "Given loaded text, When user accepts/rejects, Then UI updates and logs feedback"
  test_cases:
    - id: TC-0007
      type: integration
      description: "Accept/reject flows persist to DB"
  DoD:
    - "Accessible UI basic checks"
  links:
    spec: tech/Technical_Spec.md:1
    prd: prd/PRD - Product Requirements.md:1

- id: SH-0008
  title: "Retraining Automation (scheduler)"
  type: infra
  epic: EP-0003
  component: orchestration
  priority: P2
  size: S
  points: 3
  status: planned
  owner: eng/team
  dependencies: [SH-0005]
  start_date: 2025-11-22
  target_end: 2025-11-28
  acceptance_criteria:
    - "Given retrain conditions met, When scheduler triggers, Then retrain runs in staging and produces validated artifact"
  test_cases:
    - id: TC-0008
      type: integration
      description: "Scheduled run executes and validates model"
  DoD:
    - "Safety gates and notifications documented"

- id: SH-0009
  title: "Dockerfile & Containerization"
  type: infra
  epic: EP-0005
  component: ci/infra
  priority: P1
  size: S
  points: 3
  status: planned
  owner: eng/team
  dependencies: [SH-0002, SH-0006]
  start_date: 2025-11-10
  target_end: 2025-11-15
  acceptance_criteria:
    - "Given project root, When docker build runs, Then container runs CLI and GUI locally"
  test_cases:
    - id: TC-0009
      type: integration
      description: "Docker image builds and runs proofread examples"
  DoD:
    - "Image size documented and reproducible builds"

- id: SH-0010
  title: "CI/CD (GitHub Actions)"
  type: infra
  epic: EP-0005
  component: ci/infra
  priority: P1
  size: M
  points: 5
  status: planned
  owner: eng/team
  dependencies: [SH-0009]
  start_date: 2025-11-16
  target_end: 2025-11-24
  acceptance_criteria:
    - "Given code push, When CI runs, Then lint, tests, and build steps execute successfully"
  test_cases:
    - id: TC-0010
      type: integration
      description: "CI pipeline green on main branch"
  DoD:
    - "Secrets handling documented"
``` 

## Shard CSV (for import)

```csv
ID,Title,Type,Epic,Component,Priority,Size,Points,Status,Owner,Dependencies,Start Date,Target End,Acceptance Criteria,Test Cases,DoD,Spec Link,PRD Link,Repo Link,Design Link,Notes
SH-0001,Text Pre-Processor,feature,EP-0001,text-preprocessor,P0,S,3,planned,eng/team,[],2025-11-04,2025-11-07,"Given raw text, When pipeline runs, Then sentences are tokenized and normalized",TC-0001,"Code merged with reviews;Unit tests;Docs updated",tech/Technical_Spec.md:1,prd/PRD - Product Requirements.md:1,,,"Include normalization"
SH-0002,Grammar Model Inference Wrapper,feature,EP-0001,model-inference,P0,M,5,planned,eng/team,SH-0001,2025-11-07,2025-11-14,"Given sentences, When inference runs, Then corrections are returned per sentence",TC-0002,"Benchmarks recorded;CPU fallback",tech/Technical_Spec.md:1,prd/PRD - Product Requirements.md:1,,,"Pluggable models"
SH-0003,Semantic Validator,feature,EP-0002,semantic-validator,P0,S,3,planned,eng/team,SH-0002,2025-11-12,2025-11-16,"Given original and corrected sentence, When similarity < 0.85, Then flag for manual review",TC-0003,"Similarity unit tests",tech/Technical_Spec.md:1,prd/PRD - Product Requirements.md:1,,,"Threshold configurable"
SH-0004,Feedback DB & Logger,infra,EP-0002,feedback-store,P0,S,3,planned,eng/team,[],2025-11-04,2025-11-08,"Given a user action, When accepted/rejected, Then feedback is persisted with metadata",TC-0004,"DB migration;Backup strategy",tech/Technical_Spec.md:1,prd/PRD - Product Requirements.md:1,,,"SQLite default"
SH-0005,Retraining Preparation & Trainer Integration,feature,EP-0003,trainer,P1,M,5,planned,eng/team,"SH-0004;SH-0002",2025-11-15,2025-11-28,"Given ≥ 10 accepted edits, When prepare_dataset runs, Then a HF Dataset is produced and trainer trains",TC-0005,"Validation split;Early stopping",tech/Technical_Spec.md:1,prd/PRD - Product Requirements.md:1,,,"Safety checks"
SH-0006,CLI: proofread.py,feature,EP-0001,cli,P0,S,3,planned,eng/team,"SH-0001;SH-0002;SH-0003;SH-0004",2025-11-08,2025-11-14,"Given an input path, When CLI runs, Then corrected file and corrections log are produced",TC-0006,"E2E run",tech/Technical_Spec.md:1,prd/PRD - Product Requirements.md:1,,,"Docs included"
SH-0007,GUI Prototype (Gradio),feature,EP-0004,gui,P1,M,5,planned,eng/team,"SH-0006;SH-0004",2025-11-14,2025-11-21,"Given loaded text, When user accepts/rejects, Then UI updates and logs feedback",TC-0007,"Integration accept/reject",tech/Technical_Spec.md:1,prd/PRD - Product Requirements.md:1,,,"Accessible UI checks"
SH-0008,Retraining Automation (scheduler),infra,EP-0003,orchestration,P2,S,3,planned,eng/team,SH-0005,2025-11-22,2025-11-28,"Given retrain conditions met, When scheduler triggers, Then retrain runs in staging and produces validated artifact",TC-0008,"Scheduled run",tech/Technical_Spec.md:1,prd/PRD - Product Requirements.md:1,,,"Safety gates"
SH-0009,Dockerfile & Containerization,infra,EP-0005,ci/infra,P1,S,3,planned,eng/team,"SH-0002;SH-0006",2025-11-10,2025-11-15,"Given project root, When docker build runs, Then container runs CLI and GUI",TC-0009,"Docker build",tech/Technical_Spec.md:1,prd/PRD - Product Requirements.md:1,,,"Reproducible builds"
SH-0010,CI/CD (GitHub Actions),infra,EP-0005,ci/infra,P1,M,5,planned,eng/team,SH-0009,2025-11-16,2025-11-24,"Given code push, When CI runs, Then lint, tests, and build steps execute",TC-0010,"CI pipeline green",tech/Technical_Spec.md:1,prd/PRD - Product Requirements.md:1,,,"Secrets handling"
```

## Notes
- Each shard is independently testable; update `status` as work progresses.
- To import to Jira/Linear, use the CSV above and map fields accordingly.

End of backlog