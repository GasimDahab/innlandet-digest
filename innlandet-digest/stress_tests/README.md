# Stress Testing

Two perturbation classes selected for the final exam:

1. **Input perturbation** (malformed / out-of-scope / prompt-injection style)
2. **Dependency failure** (RSS feed unavailable or rate-limited)

Scripts in this folder inject the perturbations, capture failure propagation, apply repairs, and re-run the evaluation harness.
