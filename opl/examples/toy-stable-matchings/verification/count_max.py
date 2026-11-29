#!/usr/bin/env python3
"""Maximum number of stable matchings for sizes 1 to 3 (every instance), and the size-4 certificate.

Method: every instance (men's and women's complete strict lists) and every perfect matching; a matching is
stable when no man and woman both prefer each other to their partners.

  python count_max.py [--numbers ../numbers.json]
"""
import itertools
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))


def stable_count(n, men, women):
    rm = [[men[m].index(w) for w in range(n)] for m in range(n)]
    rw = [[women[w].index(m) for m in range(n)] for w in range(n)]
    count = 0
    for p in itertools.permutations(range(n)):
        h = [0] * n
        for m in range(n):
            h[p[m]] = m
        if not any(rm[m][w] < rm[m][p[m]] and rw[w][m] < rw[w][h[w]] for m in range(n) for w in range(n)):
            count += 1
    return count


def max_over_all(n):
    perms = list(itertools.permutations(range(n)))
    best = 0
    for men in itertools.product(perms, repeat=n):
        for women in itertools.product(perms, repeat=n):
            best = max(best, stable_count(n, men, women))
    return best


def read_instance(path):
    men, women = {}, {}
    with open(path, encoding="utf-8") as f:
        for line in f:
            s = line.split("#", 1)[0].strip()
            if s:
                side, rest = s.split(" ", 1)
                i, lst = rest.split(":")
                (men if side == "man" else women)[int(i)] = [int(t) for t in lst.split()]
    n = len(men)
    return n, [men[i] for i in range(n)], [women[i] for i in range(n)]


def main():
    nums = {}
    for n in (1, 2, 3):
        b = max_over_all(n)
        print(f"n={n} max={b}")
        nums[f"max_n{n}"] = {"value": str(b), "kind": "max", "over": f"all instances of size {n}",
                             "rounding": "exact", "printed_by": "verification/count_max.py"}
    n, men, women = read_instance(os.path.join(HERE, "certificates", "n4_ten.txt"))
    k = stable_count(n, men, women)
    print(f"certificate n4_ten.txt: {k} stable matchings")
    nums["n4_lower"] = {"value": str(k), "kind": "lower_bound", "over": "all instances of size 4",
                        "rounding": "exact", "printed_by": "verification/count_max.py"}
    if "--numbers" in sys.argv:
        with open(sys.argv[sys.argv.index("--numbers") + 1], "w", encoding="utf-8", newline="\n") as f:
            json.dump(nums, f, indent=1)
            f.write("\n")


if __name__ == "__main__":
    main()
