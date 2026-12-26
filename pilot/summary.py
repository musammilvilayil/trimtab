"""Summarise pilot results with paired bootstrap intervals. Usage: summary.py <results folder> <dataset>"""
import json, sys
import numpy as np
folder, name = sys.argv[1], sys.argv[2]
rows = [json.loads(l) for l in open(f"{folder}/{name}.jsonl", encoding="utf-8")]
s = {r["setting"]: r for r in rows if "setting" in r}
base, ctrl = s["all data"], s["all data, other seed"]
rng = np.random.default_rng(1)
n = len(base["order"])
idx = rng.integers(0, n, (5000, n))
unit = base["explain_cpu"] / base["model_calls"] * ctrl["model_calls"]  # full-data cost at the same number of samples
print(f"{name}: {n} predictions explained")
for k, r in s.items():
    if k == "all data": continue
    d = np.array(ctrl["order"]) - np.array(r["order"])
    lo, hi = np.percentile(d[idx].mean(1), [2.5, 97.5])
    print(f"{k:26} AUC {r['auc'] - base['auc']:+.3f}  acc {r['accuracy'] - base['accuracy']:+.3f} | order {np.mean(r['order']):.2f}"
          f" | drop vs control {d.mean():.2f} [{lo:.2f}, {hi:.2f}] | top 3 {np.mean(r['top3']):.0%} | explain cpu time {r['explain_cpu'] / unit - 1:+.0%}")
