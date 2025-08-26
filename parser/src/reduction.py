from __future__ import annotations
from typing import Set, Dict, Any, Tuple, List
import re
from copy import deepcopy
from .ir import ModuleIR, Node
from .properties import Property, variables_in_expr

def cone_of_influence(ir: ModuleIR, props: list[Property]) -> tuple[ModuleIR, Dict[str,Any]]:
    prop_vars: Set[str] = set()
    for p in props:
        prop_vars |= variables_in_expr(p.expr or p.raw if hasattr(p, "expr") else p.raw)
    keep_nodes: Set[str] = set(); needed: Set[str] = set(prop_vars)
    for n in reversed(ir.nodes):
        if (n.writes & needed) or (n.reads & needed):
            keep_nodes.add(n.id); needed |= (n.reads | n.writes)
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
    stats = {"prop_vars": sorted(prop_vars),
             "nodes_before": len(ir.nodes), "nodes_after": len(out.nodes),
             "vars_before": len(ir.vars), "vars_after": len(out.vars)}
    return out, stats

def _independent(n1: Node, n2: Node) -> bool:
    R1,W1 = n1.reads, n1.writes
    R2,W2 = n2.reads, n2.writes
    return not (W1 & (R2|W2)) and not (W2 & (R1|W1))

def por_stubborn_sets(ir: ModuleIR) -> tuple[ModuleIR, Dict[str,Any]]:
    out = deepcopy(ir)
    pruned = 0
    for n in out.nodes:
        if len(n.succ) <= 1: continue
        keep = [n.succ[0]]
        for s in n.succ[1:]:
            n1 = out.nodes_by_id[keep[-1]]
            n2 = out.nodes_by_id[s]
            if _independent(n1, n2):
                pruned += 1
                continue
            keep.append(s)
        n.succ = keep
    return out, {"stubborn_pruned_edges": pruned}

def por_sleepset_hint(ir: ModuleIR) -> Dict[str,Any]:
    elim = 0
    prev = None
    for n in ir.nodes:
        if prev and _independent(prev, n): elim += 1
        prev = n
    return {"sleepset_independent_adjacent": elim}

CANON_IDX = re.compile(r"__idx_\d+$")
CANON_NUM = re.compile(r"\d+$")

def _canon(v: str) -> str:
    s = CANON_IDX.sub("__idx_N", v)
    return CANON_NUM.sub("N", s)

def symmetry_reduce(ir: ModuleIR) -> tuple[ModuleIR, Dict[str,Any]]:
    signature_to_id: Dict[Tuple[str, Tuple[str,...], Tuple[str,...]], str] = {}
    out = ModuleIR(name=ir.name)
    kept = 0; collapsed = 0
    mapping: Dict[str, str] = {}

    for n in ir.nodes:
        reads_sig = tuple(sorted(_canon(x) for x in n.reads))
        writes_sig = tuple(sorted(_canon(x) for x in n.writes))
        sig = (n.kind, reads_sig, writes_sig)
        if sig in signature_to_id:
            mapping[n.id] = signature_to_id[sig]
            collapsed += 1
            continue
        mapping[n.id] = n.id
        signature_to_id[sig] = n.id
        kept += 1
        out.add(Node(id=n.id, kind=n.kind, text=n.text,
                     reads=set(n.reads), writes=set(n.writes),
                     succ=[], attrs=dict(n.attrs)))

    for n in ir.nodes:
        rep_src = mapping[n.id]
        for s in n.succ:
            rep_dst = mapping[s]
            if rep_src in out.nodes_by_id and rep_dst in out.nodes_by_id:
                out.add_edge(rep_src, rep_dst)
    out.entry = mapping.get(ir.entry, ir.entry)
    out.vars = ir.vars
    return out, {"symmetry_kept": kept, "symmetry_collapsed": collapsed}

def static_por(ir: ModuleIR) -> tuple[ModuleIR, Dict[str,Any]]:
    a, s1 = por_stubborn_sets(ir)
    s2 = por_sleepset_hint(a)
    return a, {"stubborn": s1, "sleep_hint": s2}
