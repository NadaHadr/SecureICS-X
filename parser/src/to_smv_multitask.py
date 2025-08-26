# src/to_smv_multitask.py  (NEW)
from __future__ import annotations
from typing import List, Dict, Any, Tuple
from .ir import ModuleIR

class TaskCfg:
    def __init__(self, name: str, period_ms: int, priority: int):
        self.name = name
        self.period_ms = period_ms
        self.priority = priority

def emit_smv_multitask(tasks: List[Tuple[ModuleIR, TaskCfg]], props: List[str]) -> str:
    """
    Each task gets its own pc and state vars (prefixed by task name),
    and a global scheduler controls which task advances per tick.
    Very compact but effective for safety/LTL experiments.
    """
    lines = []
    lines.append("-- Multi-task SMV model (auto-generated)")
    lines.append("MODULE main")
    # scheduler state
    task_names = [t[1].name for t in tasks]
    lines.append(f"VAR active : {{{', '.join(task_names)}}};")
    # clocks for simple period emulation
    for _, cfg in tasks:
        lines.append(f"VAR clk_{cfg.name} : 0..{max(1,cfg.period_ms)};")
    # pcs and vars
    for ir, cfg in tasks:
        ids = [n.id for n in ir.nodes] + ["done"]
        lines.append(f"VAR pc_{cfg.name} : 0..{len(ids)-1};")
        for v in ir.vars.values():
            t = "boolean" if v.vtype=="bool" else "integer"
            lines.append(f"VAR {cfg.name}__{v.name} : {t};")

    # INIT
    lines.append("INIT")
    inits = []
    inits.append(f"active = {tasks[0][1].name}")
    for ir, cfg in tasks:
        ids = [n.id for n in ir.nodes] + ["done"]
        idx = {i: k for k,i in enumerate(ids)}
        inits.append(f"pc_{cfg.name} = {idx[ir.entry] if ir.entry else 0}")
        for v in ir.vars.values():
            inits.append(f"{cfg.name}__{v.name} = { 'FALSE' if v.vtype=='bool' else 0 }")
        inits.append(f"clk_{cfg.name} = 0")
    lines.append(" & ".join(inits) + ";")

    # NEXT
    lines.append("TRANS")
    trans = []

    # simple priority scheduler: next active is the highest-priority whose clock hits period
    # we encode a round to avoid state explosion (deterministic choice)
    # Build priority order
    ordered = sorted(tasks, key=lambda x: -x[1].priority)
    # clocks update
    for _, cfg in tasks:
        trans.append(f"next(clk_{cfg.name}) = (clk_{cfg.name} + 1) mod {max(1,cfg.period_ms)}")

    # active switch (when some clock == 0, pick highest priority)
    clause = []
    for ir, cfg in ordered:
        clause.append(f"(clk_{cfg.name} = 0 ? {cfg.name} : ")
    clause.append(f"{ordered[-1][1].name}" + (")"* (len(ordered))))
    trans.append("next(active) = " + "".join(clause))

    # per-task evolution: if active==task then advance pc/vars else stutter
    for ir, cfg in tasks:
        ids = [n.id for n in ir.nodes] + ["done"]
        idx = {i: k for k,i in enumerate(ids)}
        # default stutter
        trans.append(f"active != {cfg.name} -> next(pc_{cfg.name}) = pc_{cfg.name}")
        for v in ir.vars.values():
            trans.append(f"active != {cfg.name} -> next({cfg.name}__{v.name}) = {cfg.name}__{v.name}")
        # advance
        trans.append(f"active = {cfg.name} -> CASE")
        for n in ir.nodes:
            nxt = n.succ[0] if n.succ else "done"
            cond = "TRUE"
            if n.kind == "IF" and n.attrs.get("true") and n.attrs.get("false"):
                cond = n.text
                trans.append(f"  pc_{cfg.name} = {idx[n.id]} & {cond} : next(pc_{cfg.name}) = {idx[n.attrs['true']]};")
                trans.append(f"  pc_{cfg.name} = {idx[n.id]} & !({cond}) : next(pc_{cfg.name}) = {idx[n.attrs['false']]};")
            else:
                trans.append(f"  pc_{cfg.name} = {idx[n.id]} : next(pc_{cfg.name}) = {idx[nxt]};")
            if n.kind == "ASSIGN" and ":=" in n.text:
                lhs, rhs = n.text.split(":=",1)
                lhs = lhs.strip()
                rhs = rhs.strip().rstrip(";")
                trans.append(f"  pc_{cfg.name} = {idx[n.id]} : next({cfg.name}__{lhs}) = {rhs};")
        trans.append(f"  TRUE : next(pc_{cfg.name}) = pc_{cfg.name}; esac")
    lines.append(" &\n".join(trans) + ";")

    # properties
    for p in props:
        p_line = p if p.strip().upper().startswith(("LTLSPEC","INV","SPEC")) else f"LTLSPEC {p}"
        lines.append(p_line)

    return "\n".join(lines)
