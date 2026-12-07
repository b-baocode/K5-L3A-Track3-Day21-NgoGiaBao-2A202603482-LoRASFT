#!/usr/bin/env python3
"""Bonus: evaluate an extra adapter on the SAME dev task IDs as step 3, without touching the main results.

    python steps/bonus_eval.py --adapter adapters/n21-lora-qv --tag qv
    python steps/bonus_eval.py --adapter adapters/n21-lora-both --tag both --sql-zero

Runs adapted·tool·zero and adapted·sql·few (same prompts as step 3), k = 3, temperature 0.7, and writes
results/bonus/<tag>-<contract>-<mode>.json. Base numbers are reused from step 3 (results/base-*.json):
same task IDs, same k, same prompt builder, so the comparison stays fair.
"""
import argparse
import json

from _common import ROOT, banner

from labkit import data, evaluate
from labkit.generate import HFBackend

ap = argparse.ArgumentParser()
ap.add_argument("--adapter", required=True)
ap.add_argument("--tag", required=True)
ap.add_argument("--k", type=int, default=3)
ap.add_argument("--temperature", type=float, default=0.7)
ap.add_argument("--batch", type=int, default=4)
ap.add_argument("--sql-zero", action="store_true", help="also run sql·zero (adapter trained on SQL too)")
a = ap.parse_args()

dev = [t for t in data.load_tasks() if t["split"] == "dev"]
out_dir = ROOT / "results" / "bonus"
out_dir.mkdir(parents=True, exist_ok=True)
be = HFBackend(adapter=str(ROOT / a.adapter))
plan = [("tool", "zero"), ("sql", "few")] + ([("sql", "zero")] if a.sql_zero else [])
meta = json.loads((ROOT / a.adapter / "train_meta.json").read_text(encoding="utf-8"))
summary = {"tag": a.tag, "adapter": a.adapter, "config": meta["config"], "trainable_params": meta["trainable_params"],
           "rows": meta["dataset"]["rows"], "train_min": round(meta["wall_s"] / 60, 1),
           "final_loss": meta["loss_log"][-1]["loss"] if meta["loss_log"] else None, "runs": {}}
for c, mode in plan:
    banner(f"{a.tag} · {c} · {mode}")
    r = evaluate.run(be, [t for t in dev if t["contract"] == c], c, mode=mode, k=a.k, temperature=a.temperature,
                     batch_size=a.batch, label="live")
    r["name"] = f"{a.tag}-{c}-{mode}"
    r["adapter"] = a.adapter
    r["adapter_origin"] = "student"
    (out_dir / f"{r['name']}.json").write_text(json.dumps(r, ensure_ascii=False, indent=1), encoding="utf-8")
    summary["runs"][f"{c}-{mode}"] = {k: r[k] for k in ("pass1", "pass_k", "format", "tokens_per_solved", "n_tasks")}
    print(evaluate.table([r]))
(out_dir / f"{a.tag}-summary.json").write_text(json.dumps(summary, ensure_ascii=False, indent=1), encoding="utf-8")
print(json.dumps(summary["runs"], indent=1))
