# Data quality gate

**Problem:** one bad batch can quietly corrupt a dashboard or a model.

Each row is checked against SQL rules. Bad rows are quarantined with the names of the rules they broke. If more than 5% of a batch is bad, nothing is published and the job exits with an error, which stops the pipeline.

```mermaid
flowchart LR
  A[CSV batch] --> B{SQL rules} -->|bad rows| C[quarantine.csv]
  B -->|bad share within limit| D[clean.csv]
  B -->|too many bad| E[stop pipeline]
```

## Run it
```bash
pip install -r requirements.txt
python gate.py data/orders_good.csv   # passes, 2 rows quarantined
python gate.py data/orders_bad.csv    # blocked
python -m unittest discover -s tests
```

Rules live in `rules.json`; each is a SQL expression that is true for a good row. An empty batch fails.

## Limits
- CSV input, one table at a time. Sample data is made up.
- Rules are trusted code: don't load a rules file from someone you don't trust.

---
**Need this in your pipeline?** Contact me through my GitHub profile.
