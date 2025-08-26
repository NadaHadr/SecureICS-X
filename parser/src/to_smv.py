from __future__ import annotations
from typing import List
from .ir import ModuleIR, Var
from .expr import normalize_for_smv
from .fb_semantics import smv_timer_decls, smv_timer_inits, smv_timer_nexts

def _smv_type(v: Var) -> str:
    return {"bool":"boolean","int":"integer","real":"integer","time":"integer"}.get(v.vtype,"boolean")

def emit_smv(ir: ModuleIR, ltls: List[str]) -> str:
    pcs = [n.id for n in ir.nodes] + ["done"]
    vdecl = [f"  pc : {{{','.join(pcs)}}};"]
    for v in sorted(ir.vars.values(), key=lambda x: x.name):
        vdecl.append(f"  {v.name} : {_smv_type(v)};")
    vdecl.extend(smv_timer_decls(ir))

    assigns = [f"  init(pc) := {ir.entry if ir.entry else 'done'};"]
    for v in sorted(ir.vars.values(), key=lambda x: x.name):
        assigns.append(f"  init({v.name}) := {'FALSE' if v.vtype=='bool' else 0};")
    assigns.extend(smv_timer_inits(ir))

    # next(pc)
    pc_case = ["  next(pc) := case"]
    for n in ir.nodes:
        nxt = n.succ[0] if n.succ else "done"
        if n.kind == "IF" and n.attrs.get("true") and n.attrs.get("false"):
            cond = normalize_for_smv(n.text)
            pc_case.append(f"    pc = {n.id} & ({cond}) : {n.attrs['true']};")
            pc_case.append(f"    pc = {n.id} & !({cond}) : {n.attrs['false']};")
        else:
            pc_case.append(f"    pc = {n.id} : {nxt};")
    pc_case.append("    TRUE : pc;")
    pc_case.append("  esac;")
    assigns.append("\n".join(pc_case))

    # next(vars) FROM ASSIGN nodes
    for v in sorted(ir.vars.values(), key=lambda x: x.name):
        case = [f"  next({v.name}) := case"]
        for n in ir.nodes:
            if v.name in n.writes and n.kind == "ASSIGN" and ":=" in n.text:
                _, rhs = n.text.split(":=",1)
                rhs = normalize_for_smv(rhs.strip().rstrip(";"))
                case.append(f"    pc = {n.id} : {rhs};")
        case.append(f"    TRUE : {v.name};")
        case.append("  esac;")
        assigns.append("\n".join(case))

    # timers / FB semantics
    assigns.extend(smv_timer_nexts(ir))

    specs = []
    for s in ltls:
        S = s.strip()
        specs.append(S if S.upper().startswith(("LTLSPEC","CTLSPEC")) else f"LTLSPEC {S}")

    return "MODULE main\nVAR\n" + "\n".join(vdecl) + "\nASSIGN\n" + "\n".join(assigns) + "\n\n" + "\n".join(specs) + "\n"
