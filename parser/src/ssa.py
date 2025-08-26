# src/ssa.py  (NEW)
from __future__ import annotations
from typing import Dict, Any, Tuple
import re
from copy import deepcopy
from .ir import ModuleIR, Node
from .types import parse_time_literal


# Turns IR into a block-local SSA (simple φ-free form) 
# and applies constant propagation/folding (including time literals). 
#Speeds up SMT/SMV and improves slicing.
NUM = re.compile(r"\b\d+\b")
TIME = re.compile(r"\bT#\d+(ms|s|m)\b", re.IGNORECASE)

def _fold_consts(expr: str) -> str:
    # replace time literals with ms ints
    expr = TIME.sub(lambda m: str(parse_time_literal(m.group(0)) or 0), expr)
    # simple arithmetic folding (very small; we keep it safe)
    try:
        # protect variable names by removing if non-digit present
        if any(c.isalpha() for c in expr): return expr
        return str(eval(expr, {"__builtins__":{}}))
    except Exception:
        return expr

def ssa_and_fold(ir: ModuleIR) -> ModuleIR:
    mod = deepcopy(ir)
    version: Dict[str, int] = {}
    rename: Dict[str, str] = {}

    def bump(v: str) -> str:
        version[v] = version.get(v, 0) + 1
        return f"{v}__v{version[v]}"

    for n in mod.nodes:
        if n.kind == "ASSIGN" and ":=" in n.text:
            lhs, rhs = n.text.split(":=",1)
            lhs = lhs.strip()
            rhs = rhs.strip().rstrip(";")
            rhs = _fold_consts(rhs)
            newlhs = bump(lhs)
            rename[newlhs] = lhs
            # update node text
            n.text = f"{newlhs} := {rhs};"
            # update writes/read sets
            n.writes = {newlhs}
            n.reads = {tok for tok in n.reads if tok != lhs}

    # Update subsequent reads to latest version where unambiguous (linear scan)
    lastver: Dict[str, str] = {}
    for n in mod.nodes:
        # update reads
        newreads = set()
        for r in n.reads:
            base = r.split("__v")[0]
            if base in lastver:
                newreads.add(lastver[base])
            else:
                newreads.add(r)
        n.reads = newreads
        # remember writes
        for w in n.writes:
            base = w.split("__v")[0]
            lastver[base] = w

    # Track SSA vars in mod.vars
    for base, v in lastver.items():
        if v not in mod.vars: mod.ensure_var(v, vtype=ir.vars.get(base, None).vtype if base in ir.vars else "unknown")

    return mod
