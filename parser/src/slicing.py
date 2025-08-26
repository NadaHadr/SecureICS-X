# src/slicing.py  (NEW)
from __future__ import annotations
from typing import Set, Dict, Any, Tuple, List
from copy import deepcopy
from .ir import ModuleIR, Node
from .properties import Property, variables_in_expr

### Data/control-dependence slicing per property (bigger win than plain COI).

def property_slice(ir: ModuleIR, props: List[Property]) -> tuple[ModuleIR, Dict[str,Any]]:
    need_vars: Set[str] = set()
    for p in props:
        need_vars |= variables_in_expr(p.expr or p.raw if hasattr(p, "expr") else p.raw)

    keep_nodes: Set[str] = set()
    needed = set(need_vars)
    # reverse walk (simple dependence closure)
    for n in reversed(ir.nodes):
        if (n.writes & needed) or (n.reads & needed) or n.kind in ("IF","CASE","WHILE","FOR","TIMER","CALL"):
            keep_nodes.add(n.id)
            needed |= (n.reads | n.writes)

    out = ModuleIR(name=ir.name)
    for n in ir.nodes:
        if n.id in keep_nodes:
            out.add(Node(id=n.id, kind=n.kind, text=n.text,
                         reads=set(n.reads), writes=set(n.writes),
                         succ=list(n.succ), attrs=dict(n.attrs)))
    kept = {n.id for n in out.nodes}
    for n in out.nodes:
        n.succ = [s for s in n.succ if s in kept]
    out.entry = ir.entry if ir.entry in kept else (out.nodes[0].id if out.nodes else None)
    out.vars = {k:v for k,v in ir.vars.items() if k in needed}

    return out, {"slice_nodes": len(out.nodes), "slice_vars": len(out.vars)}
