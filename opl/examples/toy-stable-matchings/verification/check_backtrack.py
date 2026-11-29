#!/usr/bin/env python3
"""Second check, written separately from count_max.py: stable matchings found by backtracking.

Men are given partners one at a time; a branch is cut as soon as two people already placed would rather be
with each other. Instances of size n are listed as rank tables, not as preference lists.

  python check_backtrack.py
"""
import itertools
import os

HERE = os.path.dirname(os.path.abspath(__file__))


def count_stable(n, rank_m, rank_w):
    """rank_m[m][w]: position of w in m's list (0 best); rank_w[w][m] likewise."""
    wife = [-1] * n
    husband = [-1] * n
    total = 0

    def blocked(m):
        w = wife[m]
        for m2 in range(m):                      # pairs between the new man and men placed before
            w2 = wife[m2]
            if rank_m[m][w2] < rank_m[m][w] and rank_w[w2][m] < rank_w[w2][m2]:
                return True
            if rank_m[m2][w] < rank_m[m2][w2] and rank_w[w][m2] < rank_w[w][m]:
                return True
        return False

    def go(m):
        nonlocal total
        if m == n:
            total += 1
            return
        for w in range(n):
            if husband[w] == -1:
                wife[m], husband[w] = w, m
                if not blocked(m):
                    go(m + 1)
                wife[m], husband[w] = -1, -1

    go(0)
    return total


def tables(n):
    """Every rank table of one person: the inverse of every list."""
    out = []
    for p in itertools.permutations(range(n)):
        r = [0] * n
        for pos, j in enumerate(p):
            r[j] = pos
        out.append(r)
    return out


def main():
    for n in (1, 2, 3):
        t = tables(n)
        best = max(count_stable(n, list(a), list(b))
                   for a in itertools.product(t, repeat=n) for b in itertools.product(t, repeat=n))
        print(f"n={n} max={best}")
    rows = {"man": {}, "woman": {}}
    with open(os.path.join(HERE, "certificates", "n4_ten.txt"), encoding="utf-8") as f:
        for line in f:
            s = line.split("#", 1)[0].split()
            if s:
                lst = [int(x) for x in s[2:]]
                r = [0] * len(lst)
                for pos, j in enumerate(lst):
                    r[j] = pos
                rows[s[0]][int(s[1].rstrip(":"))] = r
    n = len(rows["man"])
    k = count_stable(n, [rows["man"][i] for i in range(n)], [rows["woman"][i] for i in range(n)])
    print(f"certificate n4_ten.txt: {k} stable matchings")


if __name__ == "__main__":
    main()
