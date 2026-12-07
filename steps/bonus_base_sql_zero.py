#!/usr/bin/env python3
"""Bonus: base model on sql·zero (same 60 dev SQL tasks, k = 3), so the both-contracts adapter's sql·zero
has a base number with the same prompt. Writes results/bonus/base-sql-zero.json."""
import json

from _common import ROOT

from labkit import data, evaluate
from labkit.generate import HFBackend

dev = [t for t in data.load_tasks() if t["split"] == "dev" and t["contract"] == "sql"]
r = evaluate.run(HFBackend(), dev, "sql", mode="zero", k=3, temperature=0.7, batch_size=4, label="live")
r["name"] = "base-sql-zero"
(ROOT / "results" / "bonus" / "base-sql-zero.json").write_text(json.dumps(r, ensure_ascii=False, indent=1), encoding="utf-8")
print(evaluate.table([r]))
