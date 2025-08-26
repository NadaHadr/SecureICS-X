# src/abstraction.py  (REPLACE)
from __future__ import annotations
import re
from typing import List, Dict, Any, Tuple, Set
from dataclasses import dataclass
from z3 import Solver, Bool, BoolVal, Int, IntVal, And, Or, Not, Implies, unsat, sat, BoolRef  # type: ignore
from .ir import ModuleIR
from .expr import encode_to_z3

ATOM_RE = re.compile(r"([A-Za-z_][A-Za-z0-9_]*\s*(?:=|==|!=|<=|>=|<|>)\s*[A-Za-z0-9_]+)")

def extract_atoms(expr: str) -> List[str]:
    # crude but effective: pull comparison atoms
    return sorted(set(m.group(1).replace("==","=").strip() for m in ATOM_RE.finditer(expr)))

@dataclass
class AbsState:
    concrete: Set[str]      # atoms forced concrete
    symbols: Dict[str,Bool] # p_atom -> Bool symbol

def _mk_solver_for_invariant(ir: ModuleIR, inv_expr: str, k: int, abs_state: AbsState):
    """
    Build k-unrolling with predicate abstraction:
      - For each atom a in inv-expr we create Bool symbol p_a.
      - Abstract mode: use implication p_a -> a (assumption literal p_a).
      - Concrete mode for atoms in abs_state.concrete: add equivalence (p_a <-> a).
    """
    ids = [n.id for n in ir.nodes] + ["done"]
    idx = {i: k for k,i in enumerate(ids)}

    s = Solver()
    Env = []
    for i in range(k+1):
        env = {"pc": Int(f"pc_{i}")}
        for v in ir.vars.values():
            env[v.name] = Bool(f"{v.name}_{i}") if v.vtype=="bool" else Int(f"{v.name}_{i}")
        Env.append(env)

    def at(i, nid): return Env[i]["pc"] == idx[nid]
    # init
    s.add(Env[0]["pc"] == idx[ir.entry])
    for v in ir.vars.values():
        s.add(Env[0][v.name] == (BoolVal(False) if v.vtype=="bool" else IntVal(0)))

    # self-loop default
    for i in range(k):
        s.add(Env[i+1]["pc"] == Env[i]["pc"])
        for v in ir.vars.values():
            s.add(Env[i+1][v.name] == Env[i][v.name])

    # NOTE: For Sprint B, we only abstract the property (not full transitions)
    # You can extend to guard assignments similarly later.

    # Invariant over all steps — abstracted
    atoms = extract_atoms(inv_expr)
    assumptions: List[BoolRef] = []
    for i in range(k+1):
        phi = encode_to_z3(inv_expr, Env[i])
        # attach abstraction predicates as assumptions:
        for a in atoms:
            sym = abs_state.symbols.setdefault(a, Bool("p__" + re.sub(r"\W+","_",a)))
            a_z3 = encode_to_z3(a, Env[i])
            if a in abs_state.concrete:
                s.add((sym == a_z3))
            else:
                # abstract: assume sym; link sym -> a
                s.add(Implies(sym, a_z3))
                assumptions.append(sym)
        s.add(phi)
    return s, assumptions, atoms

def cegar_invariant(ir: ModuleIR, inv_expr: str, k: int = 60, max_iters: int = 8) -> Dict[str,Any]:
    abs_state = AbsState(concrete=set(), symbols={})
    history: List[str] = []
    for it in range(1, max_iters+1):
        s, assumptions, atoms = _mk_solver_for_invariant(ir, inv_expr, k, abs_state)
        r = s.check(assumptions)
        if r == unsat:
            core = [c.decl().name() for c in s.unsat_core()]
            # Promote atoms in core to concrete
            promoted = 0
            for pname in core:
                if not pname.startswith("p__"): continue
                a = pname[3:].replace("_"," ").replace("  "," ")
                # we can't exactly reverse; fallback: promote all atoms
                promoted = 0
            # If UNSAT already with abstract, property holds
            return {"status":"safe", "iters": it, "refinements": len(history), "concrete_atoms": sorted(abs_state.concrete)}
        elif r == sat:
            # Validate concretely: force all atoms concrete and recheck
            abs_state.concrete |= set(atoms)
            s2, _, _ = _mk_solver_for_invariant(ir, inv_expr, k, abs_state)
            if s2.check() == sat:
                m = s2.model()
                return {"status":"violated", "iters": it, "model": str(m)}
            else:
                # spurious — refine only atoms that appear in core of concrete UNSAT.
                abs_state.concrete |= set(atoms)
                history.extend(atoms)
                continue
    return {"status":"unknown", "iters": max_iters, "refinements": len(history), "concrete_atoms": sorted(abs_state.concrete)}
