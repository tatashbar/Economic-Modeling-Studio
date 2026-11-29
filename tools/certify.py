#!/usr/bin/env python3
"""Certificates and their checkers for the Open Problems Lab (OPL). Standard library only.

What is here:
  - DIMACS CNF and DRAT proof files: reading and writing;
  - rup_check: a checker of clausal refutations (every lemma must follow by unit propagation, RUP).
    It reads the proof a solver wrote and accepts it only if the last step is the empty clause or a
    conflict at the top level. Deletions are honoured; keeping a clause is always sound, so unit deletions
    are ignored. RAT lemmas are not accepted (the checker says which lemma failed);
  - exact rational checks of linear-programming certificates (fractions.Fraction; floating point never
    certifies anything here);
  - controls and tamper runs: a checker must accept what must be accepted, reject what must be rejected,
    and reject a damaged certificate.

Command line:
  python tools/certify.py rup <formula.cnf> <proof.drat>
  python tools/certify.py lp <certificate.json>
"""
import json
import random
import sys
from fractions import Fraction


# ------------------------------------------------------------------ DIMACS and DRAT

def read_dimacs(path):
    nvars, clauses, cur = 0, [], []
    with open(path, encoding="utf-8") as f:
        for line in f:
            s = line.strip()
            if not s or s[0] in "c%":
                continue
            if s[0] == "p":
                nvars = int(s.split()[2])
                continue
            for tok in s.split():
                v = int(tok)
                if v == 0:
                    clauses.append(cur)
                    cur = []
                else:
                    cur.append(v)
    if cur:
        clauses.append(cur)
    nvars = max([nvars] + [abs(l) for c in clauses for l in c])
    return nvars, clauses


def write_dimacs(path, nvars, clauses, comments=()):
    with open(path, "w", encoding="utf-8", newline="\n") as f:
        for c in comments:
            f.write(f"c {c}\n")
        f.write(f"p cnf {nvars} {len(clauses)}\n")
        for c in clauses:
            f.write(" ".join(map(str, c)) + " 0\n")


def read_drat(path_or_lines):
    """Text DRAT: one lemma per line, 'd' marks a deletion. Returns [(is_delete, [lits])]."""
    lines = path_or_lines
    if isinstance(path_or_lines, str):
        with open(path_or_lines, encoding="utf-8") as f:
            lines = f.read().splitlines()
    out = []
    for line in lines:
        s = line.strip() if isinstance(line, str) else line
        if not s or (isinstance(s, str) and s.startswith("c")):
            continue
        toks = s.split()
        dele = toks[0] == "d"
        lits = [int(t) for t in (toks[1:] if dele else toks)]
        if lits and lits[-1] == 0:
            lits = lits[:-1]
        out.append((dele, lits))
    return out


def write_drat(path, steps):
    with open(path, "w", encoding="utf-8", newline="\n") as f:
        for dele, lits in steps:
            f.write(("d " if dele else "") + " ".join(map(str, lits)) + (" 0\n" if lits else "0\n"))


# ------------------------------------------------------------------ RUP checker

class _Prop:
    """Unit propagation with two watched literals. Top-level assignments are never undone."""

    def __init__(self, nvars):
        self.val = [0] * (nvars + 1)     # 1 true, -1 false, 0 free (for the positive literal)
        self.trail = []
        self.clauses = []
        self.alive = []
        self.watch = {}
        self.index = {}                   # sorted clause tuple -> list of clause ids (for deletions)
        self.conflict = False             # a conflict at the top level: the formula is refuted

    def value(self, lit):
        v = self.val[abs(lit)]
        return v if lit > 0 else -v

    def _assign(self, lit):
        self.val[abs(lit)] = 1 if lit > 0 else -1
        self.trail.append(lit)

    def grow(self, n):
        if n >= len(self.val):
            self.val.extend([0] * (n + 1 - len(self.val)))

    def add(self, lits):
        lits = list(dict.fromkeys(lits))
        if any(-l in lits for l in lits):
            return                       # a tautology adds nothing
        self.grow(max([0] + [abs(l) for l in lits]))
        cid = len(self.clauses)
        self.clauses.append(lits)
        self.alive.append(True)
        self.index.setdefault(tuple(sorted(lits)), []).append(cid)
        if self.conflict:
            return
        free = [l for l in lits if self.value(l) != -1]
        if any(self.value(l) == 1 for l in lits):
            sat = [l for l in lits if self.value(l) == 1]
            rest = [l for l in lits if l not in sat]
            order = sat + rest
        else:
            order = free + [l for l in lits if l not in free]
        lits[:] = order
        if len(lits) >= 2:
            self.watch.setdefault(lits[0], []).append(cid)
            self.watch.setdefault(lits[1], []).append(cid)
        if not free:
            self.conflict = True
        elif len(free) == 1 and self.value(free[0]) == 0:
            self._assign(free[0])
            if not self.propagate(len(self.trail) - 1):
                self.conflict = True

    def delete(self, lits):
        ids = self.index.get(tuple(sorted(set(lits))))
        if not ids:
            return
        cid = ids.pop()
        if len(self.clauses[cid]) >= 2:
            self.alive[cid] = False       # unit clauses are kept: keeping is sound

    def propagate(self, start):
        i = start
        while i < len(self.trail):
            false_lit = -self.trail[i]
            i += 1
            ws = self.watch.get(false_lit, [])
            keep = []
            j = 0
            while j < len(ws):
                cid = ws[j]
                j += 1
                if not self.alive[cid]:
                    continue
                c = self.clauses[cid]
                if c[0] == false_lit:
                    c[0], c[1] = c[1], c[0]
                if self.value(c[0]) == 1:
                    keep.append(cid)
                    continue
                moved = False
                for k in range(2, len(c)):
                    if self.value(c[k]) != -1:
                        c[1], c[k] = c[k], c[1]
                        self.watch.setdefault(c[1], []).append(cid)
                        moved = True
                        break
                if moved:
                    continue
                keep.append(cid)
                if self.value(c[0]) == -1:
                    keep.extend(ws[j:])
                    self.watch[false_lit] = keep
                    return False
                self._assign(c[0])
            self.watch[false_lit] = keep
        return True

    def implied(self, lemma):
        """True if the lemma follows by unit propagation (assign its negation, expect a conflict)."""
        if self.conflict:
            return True
        self.grow(max([0] + [abs(l) for l in lemma]))
        mark = len(self.trail)
        ok = False
        for l in lemma:
            v = self.value(l)
            if v == 1:
                ok = True
                break
            if v == 0:
                self._assign(-l)
        if not ok:
            ok = not self.propagate(mark)
        for lit in self.trail[mark:]:
            self.val[abs(lit)] = 0
        del self.trail[mark:]
        return ok


def rup_check(nvars, clauses, proof):
    """Check a refutation. proof: [(is_delete, lits)]. Returns a dict with ok, lemmas, and a reason."""
    p = _Prop(nvars)
    for c in clauses:
        p.add(list(c))
    if p.conflict:
        return {"ok": True, "lemmas": 0, "reason": "the formula is refuted by unit propagation alone"}
    n = 0
    for k, (dele, lits) in enumerate(proof):
        if dele:
            p.delete(lits)
            continue
        n += 1
        if not p.implied(lits):
            return {"ok": False, "lemmas": n, "reason": f"lemma {n} (proof line {k + 1}) does not follow by unit propagation"}
        if not lits:
            return {"ok": True, "lemmas": n, "reason": "empty clause derived"}
        p.add(list(lits))
        if p.conflict:
            return {"ok": True, "lemmas": n, "reason": "conflict at the top level"}
    return {"ok": False, "lemmas": n, "reason": "the proof ends without the empty clause"}


# ------------------------------------------------------------------ exact LP certificates

def F(x):
    """An exact number from an int, a fraction string 'p/q' or a decimal string. Floats are refused."""
    if isinstance(x, float):
        raise TypeError("floating point is not allowed in a certificate; write the number as 'p/q' or a decimal string")
    return Fraction(x)


def lp_bound(cert):
    """Certificate for: maximize c.x subject to A x <= b, x >= 0.
    'x' (optional): a feasible point; gives a lower bound c.x, exactly.
    'y' (optional): dual multipliers y >= 0 with A^T y >= c; gives the upper bound b.y, exactly.
    Returns {'ok', 'lower', 'upper', 'problems'} with bounds as strings 'p/q'."""
    A = [[F(v) for v in row] for row in cert["A"]]
    b = [F(v) for v in cert["b"]]
    c = [F(v) for v in cert["c"]]
    probs, lower, upper = [], None, None
    if "x" in cert:
        x = [F(v) for v in cert["x"]]
        if any(v < 0 for v in x):
            probs.append("x has a negative entry")
        for i, row in enumerate(A):
            if sum(a * v for a, v in zip(row, x)) > b[i]:
                probs.append(f"row {i} of A x <= b fails")
        lower = sum(a * v for a, v in zip(c, x))
    if "y" in cert:
        y = [F(v) for v in cert["y"]]
        if any(v < 0 for v in y):
            probs.append("y has a negative entry")
        for j in range(len(c)):
            if sum(A[i][j] * y[i] for i in range(len(A))) < c[j]:
                probs.append(f"column {j} of A^T y >= c fails")
        upper = sum(bi * yi for bi, yi in zip(b, y))
    out = {"ok": not probs, "problems": probs,
           "lower": None if lower is None else str(lower), "upper": None if upper is None else str(upper)}
    if lower is not None and upper is not None and not probs:
        out["optimal"] = lower == upper
    return out


# ------------------------------------------------------------------ controls and tampering

def controls(check, cases):
    """cases: [(name, input, expected)]. check(input) -> answer. Returns the list of mismatches (empty = pass)."""
    bad = []
    for name, inp, want in cases:
        got = check(inp)
        if got != want:
            bad.append({"case": name, "expected": want, "got": got})
    return bad


def tamper_lines(lines, seed=0, kinds=("drop", "flip", "truncate")):
    """Damaged copies of a line-based certificate: drop a line, flip the sign of a number, cut the end off."""
    rng = random.Random(seed)
    out = []
    body = [i for i, l in enumerate(lines) if l.strip() and not l.lstrip().startswith(("c", "#", "p"))]
    for kind in kinds:
        new = list(lines)
        if kind == "drop" and body:
            del new[rng.choice(body)]
        elif kind == "flip" and body:
            i = rng.choice(body)
            toks = new[i].split()
            nums = [k for k, t in enumerate(toks) if t.lstrip("-").isdigit() and t != "0"]
            if nums:
                k = rng.choice(nums)
                toks[k] = str(-int(toks[k]))
                new[i] = " ".join(toks)
        elif kind == "truncate" and body:
            new = new[: body[len(body) // 2]]
        out.append((kind, new))
    return out


def main(argv):
    if len(argv) >= 3 and argv[0] == "rup":
        nv, cl = read_dimacs(argv[1])
        r = rup_check(nv, cl, read_drat(argv[2]))
        print(("ACCEPTED" if r["ok"] else "REJECTED") + f": {r['reason']} ({r['lemmas']} lemmas)")
        return 0 if r["ok"] else 1
    if len(argv) >= 2 and argv[0] == "lp":
        with open(argv[1], encoding="utf-8") as f:
            r = lp_bound(json.load(f))
        print(json.dumps(r, indent=1))
        return 0 if r["ok"] else 1
    print(__doc__)
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
