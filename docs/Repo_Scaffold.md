# Repo Scaffold & Requirements

Metadata:
- Doc ID: RS-0001
- Date: 2025-11-03

Purpose: describe the recommended repository layout and provide file templates and commands to scaffold the project locally.

Recommended Repo Layout
- [`src/`](src/:1) — core modules (preprocessor, inference, validator, trainer)
- [`cli/`](cli/:1) — CLI entry points (e.g., proofread.py)
- [`gui/`](gui/:1) — Gradio UI
- [`tests/`](tests/:1) — unit/integration tests
- [`docs/`](docs/:1) — design docs
- [`Dockerfile`](Dockerfile:1)
- [`requirements.txt`](requirements.txt:1)
- [`.github/workflows/ci.yml`](.github/workflows/ci.yml:1)

Quick commands to scaffold
```bash
mkdir -p src cli gui tests .github/workflows docs
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

requirements file template: [`requirements.txt`](requirements.txt:1)
```text
torch>=1.13.0
transformers>=4.30.0
sentencepiece
sentence-transformers
language-tool-python
nltk
spacy
datasets
gradio
pytest
black
flake8
```

Dockerfile (minimal): refer [`Dockerfile`](Dockerfile:1)
```dockerfile
FROM python:3.10-slim
WORKDIR /app
COPY requirements.txt /app/
RUN pip install --no-cache-dir -r requirements.txt
COPY . /app
CMD ["python", "cli/proofread.py", "--help"]
```

Minimal CLI template: [`cli/proofread.py`](cli/proofread.py:1)
```python
import argparse
from src.pipeline import ProofreaderPipeline

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--input", required=True)
    parser.add_argument("--export", required=False)
    args = parser.parse_args()

    pipeline = ProofreaderPipeline()
    corrected = pipeline.run_file(args.input)
    if args.export:
        with open(args.export, "w", encoding="utf-8") as f:
            f.write(corrected)

if __name__ == "__main__":
    main()
```

Minimal pipeline module reference: [`src/pipeline.py`](src/pipeline.py:1)
- Implement functions: run_file, run_text, sentence_split, apply_corrections

CI sample: [`.github/workflows/ci.yml`](.github/workflows/ci.yml:1)
```yaml
name: CI
on: [push, pull_request]
jobs:
  test:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - name: Set up Python
        uses: actions/setup-python@v4
        with:
          python-version: 3.10
      - name: Install deps
        run: |
          python -m pip install --upgrade pip
          pip install -r requirements.txt
      - name: Run tests
        run: |
          pytest -q
```

Next steps (actionable)
1. Create the files locally using the commands above.
2. Implement `src/preprocessor.py`, `src/inference.py`, `src/validator.py`, `src/db.py` according to [`tech/Technical_Spec.md`](tech/Technical_Spec.md:1).
3. Run unit tests from [`tests/Test_Plan.md`](tests/Test_Plan.md:1).

Notes / ASSUMPTIONS
- ASSUMPTION: Users have Python 3.10+ and pip.
- ASSUMPTION: Heavy model training should be run on a machine with a GPU or with user-provided quantized models.

End of document