"""Synthetic data for the toy replication example (seed fixed). Writes data/data.csv."""
import csv
import os
import random

rng = random.Random(20261129)
rows = []
for i in range(300):
    year = 2000 + i // 15
    x = rng.gauss(0, 1)
    z = 0.5 * x + rng.gauss(0, 1)
    e = rng.gauss(0, 1) if i % 37 else rng.gauss(0, 6)   # a few large shocks
    y = 1.0 + 0.40 * x + 0.30 * z + e
    rows.append({"id": i, "year": year, "x": round(x, 6), "z": round(z, 6), "y": round(y, 6)})
with open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "data.csv"), "w", newline="") as f:
    w = csv.DictWriter(f, fieldnames=list(rows[0]))
    w.writeheader()
    w.writerows(rows)
print(len(rows), "rows")
