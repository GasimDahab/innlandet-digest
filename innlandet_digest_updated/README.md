# Innlandet Public Announcements Digest – Final Harness

Agentic harness that aggregates official public announcements from Innlandet (Statsforvalteren i Innlandet + NRK Innlandet) and produces a plain-language digest.

## Stages
1. **Fetch** – official RSS feeds
2. **Parse & filter** – structured items + keyword relevance
3. **Summarise** – LLM agent stage that loads `context/agent_instructions.md` (falls back to deterministic summary if no API key)
4. **Output** – `output/digest.json` + `output/digest.md`

## Safe operation
Permission scoping, secrets via environment variables, item-count budget / kill switch, and human-in-the-loop gate are implemented in `scripts/safe_ops.py`.

## Evaluation
```bash
python evaluation/run_evaluation.py
```
Runs a fixed test set of 24 cases (typical, boundary, rejection, malformed) and writes quantitative results to `evaluation/evaluation_results.json`.

## Run
```bash
pip install -r requirements.txt
python scripts/run_digest.py
python scripts/check_digest.py
```

Set `OPENAI_API_KEY` to enable the real LLM summarisation stage. Without the key the deterministic fallback is used.

## Language options
- `no` – Norwegian (default)
- `en` – English
- `pl` – Polish

```bash
python scripts/run_digest.py --lang en
python scripts/run_digest.py --lang pl
```

## Local web interface
```bash
python app.py
```
Then open http://127.0.0.1:5000

## Stress tests
```bash
python stress_tests/01_input_perturbation.py
python stress_tests/02_dependency_failure.py
```
Results are written as JSON in the same folder.

## Repository
https://github.com/GasimDahab/innlandet-digest

The submission commit is tagged `exam`.
