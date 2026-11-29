#!/usr/bin/env python3
"""Optional solver back ends for the Open Problems Lab (OPL): SAT (python-sat), SMT (z3), LP (scipy).

None of them is required by the studio. available() says what is installed; a call to a missing back end
raises Missing, which the protocol reports as code 801 with the package to install. Solvers PROPOSE answers;
anything that will be claimed is certified separately (tools/certify.py) or re-checked by a second program.

  python tools/solvers.py            list the back ends found
"""
import importlib
import sys

SAT_SOLVERS = ("cadical195", "glucose4", "minisat22", "lingeling", "cadical153", "glucose3", "maplechrono")
PROOF_SOLVERS = ("cadical195", "glucose4", "lingeling", "cadical153", "glucose3")


class Missing(RuntimeError):
    pass


def _have(mod):
    try:
        importlib.import_module(mod)
        return True
    except Exception:
        return False


def available():
    out = {"pysat": _have("pysat.solvers"), "z3": _have("z3"), "scipy": _have("scipy.optimize")}
    if out["pysat"]:
        from pysat.solvers import Solver
        ok = []
        for n in SAT_SOLVERS:
            try:
                with Solver(name=n, bootstrap_with=[[1]]) as s:
                    s.solve()
                ok.append(n)
            except Exception:
                pass
        out["sat_solvers"] = ok
    return out


def _pysat():
    try:
        from pysat.solvers import Solver
        return Solver
    except Exception as x:  # pragma: no cover
        raise Missing("python-sat is not installed (pip install python-sat)") from x


def solve(clauses, solver="cadical195", proof=False, assumptions=()):
    """Returns {'sat': bool, 'model': [lits] or None, 'proof': [lines] or None, 'solver': name}."""
    Solver = _pysat()
    if proof and solver not in PROOF_SOLVERS:
        raise Missing(f"{solver} cannot write a proof; use one of {', '.join(PROOF_SOLVERS)}")
    with Solver(name=solver, bootstrap_with=[list(c) for c in clauses], with_proof=proof) as s:
        sat = s.solve(assumptions=list(assumptions))
        out = {"sat": bool(sat), "solver": solver, "model": s.get_model() if sat else None, "proof": None}
        if proof and not sat:
            out["proof"] = [str(l) for l in (s.get_proof() or [])]
    return out


def enumerate_models(clauses, project, solver="cadical195", limit=None):
    """All models projected onto the variables in `project` (each found once, by blocking clauses)."""
    Solver = _pysat()
    project = list(project)
    found = []
    with Solver(name=solver, bootstrap_with=[list(c) for c in clauses]) as s:
        while s.solve():
            m = s.get_model()
            pos = set(l for l in m if l > 0)
            proj = [v if v in pos else -v for v in project]
            found.append(proj)
            if limit and len(found) >= limit:
                break
            s.add_clause([-l for l in proj])
    return found


def z3():
    try:
        return importlib.import_module("z3")
    except Exception as x:  # pragma: no cover
        raise Missing("z3 is not installed (pip install z3-solver)") from x


if __name__ == "__main__":
    import json
    print(json.dumps(available(), indent=1))
    sys.exit(0)
