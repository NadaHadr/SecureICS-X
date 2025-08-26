from __future__ import annotations
from typing import List, Dict, Any
from .ir import ModuleIR, Node


# – reusable semantics for TON/TOF 

def smv_timer_decls(ir: ModuleIR) -> List[str]:
    decls: List[str] = []
    for n in ir.nodes:
        if n.kind == "TIMER":
            # elapsed counter and output; allow explicit Q if provided
            decls.append(f"  {n.id}_t : integer;")
            qname = n.attrs.get("out", f"{n.id}_Q")
            if qname not in ir.vars:
                decls.append(f"  {qname} : boolean;")
    return decls

def smv_timer_inits(ir: ModuleIR) -> List[str]:
    inits: List[str] = []
    for n in ir.nodes:
        if n.kind == "TIMER":
            inits.append(f"  init({n.id}_t) := 0;")
            qname = n.attrs.get("out", f"{n.id}_Q")
            inits.append(f"  init({qname}) := FALSE;")
    return inits

def smv_timer_nexts(ir: ModuleIR) -> List[str]:
    nxts: List[str] = []
    for n in ir.nodes:
        if n.kind != "TIMER": continue
        PT = int(n.attrs.get("PT_ms", 0))
        qname = n.attrs.get("out", f"{n.id}_Q")
        if n.attrs.get("timer") == "TON":
            nxts.append(f"  next({n.id}_t) := case pc = {n.id} : {n.id}_t + 1; TRUE : {n.id}_t; esac;")
            nxts.append(f"  next({qname}) := case pc = {n.id} & {n.id}_t >= {PT} : TRUE; pc = {n.id} & {n.id}_t < {PT} : FALSE; TRUE : {qname}; esac;")
        elif n.attrs.get("timer") == "TOF":
            nxts.append(f"  next({n.id}_t) := case pc = {n.id} : {n.id}_t + 1; TRUE : {n.id}_t; esac;")
            # simple abstraction: Q goes FALSE after PT
            nxts.append(f"  next({qname}) := case pc = {n.id} & {n.id}_t >= {PT} : FALSE; TRUE : {qname}; esac;")
        else:
            nxts.append(f"  next({n.id}_t) := case pc = {n.id} : {n.id}_t + 1; TRUE : {n.id}_t; esac;")
    return nxts

# -------- Z3 helper --------
from z3 import IntVal, BoolVal, And, Or, Not, Implies  # type: ignore

def z3_apply_timer_transition(n: Node, Env, step: int, constraints: list) -> None:
    """
    Update (symbolically) the elapsed counter and Q for TON/TOF when pc == n.
    """
    pc_is = lambda k: Env[step]["pc"] == k
    # map node ids to numeric indices must be handled by caller. This helper
    # assumes caller guards with Implies(pc==idx[n.id], ...)
    # We just implement the value updates using Env dict naming.
    t_curr = Env[step].get(f"{n.id}_t")
    if t_curr is None:
        # lazily create counters if not present
        from z3 import Int
        Env[step][f"{n.id}_t"] = Int(f"{n.id}_t_{step}")
        Env[step+1][f"{n.id}_t"] = Int(f"{n.id}_t_{step+1}")
        t_curr = Env[step][f"{n.id}_t"]
    t_next = Env[step+1].get(f"{n.id}_t")
    if t_next is None:
        from z3 import Int
        Env[step+1][f"{n.id}_t"] = Int(f"{n.id}_t_{step+1}")
        t_next = Env[step+1][f"{n.id}_t"]

    from z3 import IntVal
    constraints.append(Implies(True, Env[step+1][f"{n.id}_t"] == t_curr + 1))

    qname = n.attrs.get("out", f"{n.id}_Q")
    if qname not in Env[step]:
        # decide type bool
        from z3 import Bool
        Env[step][qname] = Bool(f"{qname}_{step}")
        Env[step+1][qname] = Bool(f"{qname}_{step+1}")

    PT = int(n.attrs.get("PT_ms", 0))
    if n.attrs.get("timer") == "TON":
        constraints.append(Implies(True, Env[step+1][qname] == (t_curr >= IntVal(PT))))
    elif n.attrs.get("timer") == "TOF":
        constraints.append(Implies(True, Env[step+1][qname] == Not(t_curr >= IntVal(PT))))
