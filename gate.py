"""Blocks bad rows before they reach a dashboard or model."""
import argparse, json, sys
from pathlib import Path

import duckdb


def run(source, rules_path, out="out", max_bad=0.05):
    """Splits rows into clean and quarantine. Publishes clean rows only if the gate passes."""
    rules = json.loads(Path(rules_path).read_text())  # rule name -> SQL that is TRUE for a good row
    out = Path(out)
    out.mkdir(parents=True, exist_ok=True)
    clean, quarantine = out / "clean.csv", out / "quarantine.csv"
    clean.unlink(missing_ok=True)  # a failed run must not leave yesterday's output looking current

    db = duckdb.connect()
    db.read_csv(str(source), all_varchar=True).create("raw")
    # NULL counts as a failure, so a rule never passes by accident
    failed = ", ".join(f"CASE WHEN coalesce(({sql}), false) THEN NULL ELSE '{name}' END"
                       for name, sql in rules.items())
    db.execute(f"CREATE TABLE checked AS SELECT *, concat_ws(',', {failed}) AS failed_rules FROM raw")
    total, bad = db.execute("SELECT count(*), count(*) FILTER (failed_rules <> '') FROM checked").fetchall()[0]
    counts = {name: db.execute("SELECT count(*) FROM checked WHERE list_contains(string_split(failed_rules, ','), ?)",
                               [name]).fetchall()[0][0] for name in rules}
    passed = total > 0 and bad / total <= max_bad
    db.sql("SELECT * FROM checked WHERE failed_rules <> ''").write_csv(str(quarantine))
    if passed:
        db.sql("SELECT * EXCLUDE failed_rules FROM checked WHERE failed_rules = ''").write_csv(str(clean))
    return {"rows": total, "bad": bad, "passed": passed, "failures_by_rule": counts}


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("source")
    ap.add_argument("--rules", default="rules.json")
    ap.add_argument("--out", default="out")
    ap.add_argument("--max-bad", type=float, default=0.05, help="highest allowed share of bad rows")
    args = ap.parse_args()
    result = run(args.source, args.rules, args.out, args.max_bad)
    print(json.dumps(result, indent=2))
    sys.exit(0 if result["passed"] else 1)


if __name__ == "__main__":
    main()
