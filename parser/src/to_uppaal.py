# src/to_uppaal.py  (REPLACE)
from __future__ import annotations
from xml.sax.saxutils import escape
from .ir import ModuleIR

def _tpl_header(name: str, decl: str = "") -> str:
    return f'<template><name>{escape(name)}</name><declaration>{escape(decl)}</declaration>'

def _loc(id_: str, x: int, y: int, name: str = "") -> str:
    nm = f"<name>{escape(name or id_)}</name>" if (name or id_) else ""
    return f'<location id="{escape(id_)}" x="{x}" y="{y}">{nm}</location>'

def _init(ref: str) -> str:
    return f'<init ref="{escape(ref)}"/>'

def _edge(src: str, dst: str, guard: str | None = None, sync: str | None = None, assign: str | None = None) -> str:
    g = f'<label kind="guard">{escape(guard)}</label>' if guard else ''
    s = f'<label kind="synchronisation">{escape(sync)}</label>' if sync else ''
    a = f'<label kind="assignment">{escape(assign)}</label>' if assign else ''
    return f'<transition><source ref="{escape(src)}"/><target ref="{escape(dst)}"/>{g}{s}{a}</transition>'

def _tpl_footer() -> str:
    return '</template>'

def _ton_template(name: str) -> str:
    # TON: IN -> after PT, Q=1; reset on IN=0
    decl = "clock x; const int PT;"
    body = []
    body.append(_tpl_header(name, decl))
    body.append(_loc("Idle", 0,0,"Idle"))
    body.append(_loc("Timing", 200,0,"Timing"))
    body.append(_loc("Done", 400,0,"Q=1"))
    body.append(_init("Idle"))
    # transitions (guards are expressed as parameters to be bound at instance)
    body.append(_edge("Idle","Timing", guard="IN", assign="x:=0"))
    body.append(_edge("Timing","Done", guard="x >= PT"))
    body.append(_edge("Timing","Idle", guard="!IN", assign="x:=0"))
    body.append(_edge("Done","Idle", guard="!IN"))
    body.append(_tpl_footer())
    return "".join(body)

def _tof_template(name: str) -> str:
    # TOF: when IN goes 0, Q stays 1 for PT then 0
    decl = "clock x; const int PT;"
    b=[]
    b.append(_tpl_header(name, decl))
    b.append(_loc("Q1", 0,0,"Q=1"))
    b.append(_loc("OffDelay", 200,0,"OffDelay"))
    b.append(_loc("Q0", 400,0,"Q=0"))
    b.append(_init("Q0"))
    b.append(_edge("Q0","Q1", guard="IN"))
    b.append(_edge("Q1","OffDelay", guard="!IN", assign="x:=0"))
    b.append(_edge("OffDelay","Q0", guard="x >= PT"))
    b.append(_edge("OffDelay","Q1", guard="IN"))
    b.append(_tpl_footer())
    return "".join(b)

def _tp_template(name: str) -> str:
    # TP: pulse of length PT on rising IN
    decl = "clock x; const int PT;"
    b=[]
    b.append(_tpl_header(name, decl))
    b.append(_loc("Low", 0,0,"Q=0"))
    b.append(_loc("Pulse", 200,0,"Q=1"))
    b.append(_init("Low"))
    b.append(_edge("Low","Pulse", guard="riseIN", assign="x:=0"))
    b.append(_edge("Pulse","Low", guard="x >= PT"))
    b.append(_tpl_footer())
    return "".join(b)

def emit_uppaal(ir: ModuleIR) -> str:
    """
    Build an NTA with:
      - PLC template (pc graph)
      - One template instance per TIMER node (TON/TOF/TP)
      - Channels to sync timer evaluation on step boundaries
    """
    sys_lines = []
    decl_global = ["broadcast chan tick;"]

    # Timer templates
    templates = []
    ton_names, tof_names, tp_names = [], [], []
    for n in ir.nodes:
        if n.kind == "TIMER":
            tkind = (n.attrs.get("timer") or "TON").upper()
            nm = f"{tkind}_{n.id}"
            if tkind == "TON":
                templates.append(_ton_template(nm)); ton_names.append(nm)
            elif tkind == "TOF":
                templates.append(_tof_template(nm)); tof_names.append(nm)
            else:
                templates.append(_tp_template(nm)); tp_names.append(nm)

    # PLC template
    plc = []
    plc.append(_tpl_header(f"PLC_{ir.name}", "clock t; const int Tscan = 10;"))
    # locations
    for i, n in enumerate(ir.nodes):
        x = 220 * (i % 6); y = 160 * (i // 6)
        plc.append(_loc(n.id, x,y, n.id))
    plc.append(_loc("done", 0, 500, "done"))
    plc.append(_init(ir.entry or "done"))
    # edges
    for n in ir.nodes:
        if n.kind == "IF" and n.attrs.get("true") and n.attrs.get("false"):
            plc.append(_edge(n.id, n.attrs["true"], guard=n.text))
            plc.append(_edge(n.id, n.attrs["false"], guard=f"!({n.text})"))
        elif n.kind == "TIMER":
            nxt = n.succ[0] if n.succ else "done"
            PT = int(n.attrs.get("PT_ms",0))
            # sync with its timer instance using "tick"
            plc.append(_edge(n.id, nxt, guard=f"t <= Tscan && x_{n.id} >= {PT}", sync="tick!"))
        else:
            nxt = n.succ[0] if n.succ else "done"
            plc.append(_edge(n.id, nxt, guard="t <= Tscan", sync="tick!"))
    plc.append(_tpl_footer())
    templates.append("".join(plc))

    # System: instantiate all timers with a local clock alias x_<id> by convention
    sys_decl = []
    for n in ir.nodes:
        if n.kind == "TIMER":
            tkind = (n.attrs.get("timer") or "TON").upper()
            PT = int(n.attrs.get("PT_ms",0))
            inst = f"{tkind}_{n.id}"
            # Constant PT is bound via system decl in current NTA (UPPAAL style: consts are global).
            # We emulate by comment; users can set PT via template parameters in Pro edition.
            sys_decl.append(f"// Instantiate {inst} with PT={PT} (bind x -> x_{n.id} by modeling convention)")
    system_line = "system " + ", ".join([f"PLC_{ir.name}"] + ton_names + tof_names + tp_names) + ";"

    nta = f"""<?xml version="1.0" encoding="utf-8"?>
<nta>
  <declaration>{escape("\\n".join(decl_global))}</declaration>
  {"".join(templates)}
  <system>{escape("\\n".join(sys_decl))}\n{escape(system_line)}</system>
</nta>
"""
    return nta
