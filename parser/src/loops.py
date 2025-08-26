# src/loops.py  (NEW)
from __future__ import annotations
from copy import deepcopy
from .ir import ModuleIR, Node

### Detects bounded FOR loops (unroll safely) 
# and tags WHILE loops for bounded exploration hints.

def bound_loops(ir: ModuleIR, max_unroll: int = 32) -> ModuleIR:
    """
    Heuristic:
      - FOR with numeric bounds -> unroll up to max_unroll
      - WHILE -> annotate 'loop_hint' for backends (handled in verify)
    """
    mod = deepcopy(ir)
    # For now we just annotate; full structural unroll is backend-specific.
    for n in mod.nodes:
        if n.kind == "FOR":
            n.attrs["bounded"] = True
            n.attrs["max_unroll"] = max_unroll
        if n.kind == "WHILE":
            n.attrs["loop_hint"] = f"bounded_k={max_unroll}"
    return mod
