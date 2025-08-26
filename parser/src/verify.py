# src/verify.py  (REPLACE)
from __future__ import annotations
from typing import List, Dict, Any, Optional
import shutil, subprocess, tempfile, os, re

from z3 import Solver, Bool, BoolVal, Int, IntVal, And, Or, Not, If, Implies, sat  # type: ignore

from .ir import ModuleIR
from .properties import Property, parse_property
from .slicing import property_slice
from .reduction import cone_of_influence, static_por, symmetry_reduce
from .ssa import ssa_and_fold
from .loops import bound_loops
from .to_smv import emit_smv
from .expr import encode_to_z3
from .fb_semantics import z3_apply_timer_transition
from .module_summary import z3_apply_contract
from .trace_map import map_trace_to_lines
from .config import NUXMV_MODE, NuXmvMode, BMC_MAX_STEPS
from .abstraction import cegar_invariant

def _mc_path() -> Optional[str]:
    return shutil.which("nuXmv") or shutil.which("nusmv") or shutil.which("NuSMV")

def _parse_smv_trace(stdout: str) -> Dict[str, Any]:
    trace = []; state = None
    for line in stdout.splitlines():
        m = re.search(r"-> State:\s+(\S+)\s+<-", line)
        if m:
            if state: trace.append(state)
            state = {"idx": m.group(1), "vars": {}}
            continue
        m2 = re.match(r"\s*([A-Za-z_][A-Za-z0-9_\.]*)\s*=\s*(.+)", line)
        if m2 and state is not None:
            state["vars"][m2.group(1).strip()] = m2.group(2).strip()
    if state: trace.append(state)
    return {"trace": trace, "length": len(trace)}

def _write_mode_script(mode: str, model_path: str):
    if "nuXmv" not in (_mc_path() or ""): return
    if mode == NuXmvMode.IC3:
        script = "go\ncheck_ltlspec_ic3 -i\n"
    elif mode == NuXmvMode.BMC:
        script = f"go_bmc\nbmc_setup\ncheck_ltlspec_bmc_inc -k {BMC_MAX_STEPS}\n"
    else:
        script = ""
    if script:
        with open(model_path + ".cmd", "w", encoding="utf-8") as f:
            f.write(script)

def verify_with_smv(ir: ModuleIR, props: List[str]) -> Dict[str, Any]:
    exe = _mc_path()
    if not exe: return {"tool":"SMV","available": False, "note":"nuXmv/NuSMV not found in PATH."}
    smv = emit_smv(ir, props)
    with tempfile.TemporaryDirectory() as d:
        smv_path = os.path.join(d, "model.smv")
        with open(smv_path, "w", encoding="utf-8") as f: f.write(smv)
        _write_mode_script(NUXMV_MODE, smv_path)
        cmd = ["nuXmv", "-source", smv_path + ".cmd", smv_path] if "nuXmv" in exe and NUXMV_MODE!="classic" else [exe, smv_path]
        out = subprocess.run(cmd, capture_output=True, text=True)
        res = {"tool":"SMV","available": True,"mode": NUXMV_MODE,
               "returncode": out.returncode, "stdout": out.stdout, "stderr": out.stderr}
        if "Counterexample" in out.stdout:
            ce = _parse_smv_trace(out.stdout)
            res["counterexample"] = ce
        return res

def verify_invariant_z3(ir: ModuleIR, expr: str, k: int = 60) -> Dict[str,Any]:
    if not ir.entry: return {"tool":"z3","available":True,"status":"unknown","note":"empty program"}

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
    s.add(Env[0]["pc"] == idx[ir.entry])
    for v in ir.vars.values():
        s.add(Env[0][v.name] == (BoolVal(False) if v.vtype=="bool" else IntVal(0)))

    for i in range(k):
        s.add(Env[i+1]["pc"] == Env[i]["pc"])
        for v in ir.vars.values():
            s.add(Env[i+1][v.name] == Env[i][v.name])

        for n in ir.nodes:
            if n.kind == "IF" and n.attrs.get("true") and n.attrs.get("false"):
                cond = encode_to_z3(n.text, Env[i])
                s.add(Implies(at(i, n.id),
                              Or(And(cond, Env[i+1]["pc"] == idx[n.attrs["true"]]),
                                 And(Not(cond), Env[i+1]["pc"] == idx[n.attrs["false"]]))))
            else:
                nxt = n.succ[0] if n.succ else "done"
                s.add(Implies(at(i, n.id), Env[i+1]["pc"] == idx[nxt]))

            if n.kind == "ASSIGN" and ":=" in n.text:
                lhs, rhs = n.text.split(":=",1)
                lhs = lhs.strip()
                zrhs = encode_to_z3(rhs, Env[i])
                s.add(Implies(at(i, n.id), Env[i+1][lhs] == zrhs))

            if n.kind == "TIMER":
                from .fb_semantics import z3_apply_timer_transition
                z3_apply_timer_transition(n, Env, i, constraints := [])
                for c in constraints: s.add(c)

            if n.kind == "CALL":
                fbname = re.split(r"[^A-Za-z0-9_]", n.text)[0]
                from .module_summary import z3_apply_contract
                z3_apply_contract(fbname, Env, i, constraints := [])
                for c in constraints: s.add(c)

    inv = [encode_to_z3(expr, Env[i]) for i in range(k+1)]
    for i in range(k+1): s.add(inv[i])

    res = s.check()
    status = "safe" if res == sat else "violated"
    return {"tool":"z3","available":True,"status":status,"k":k}

def cooperative_verify(ir: ModuleIR, properties: List[str], use_cegar: bool = True) -> Dict[str,Any]:
    props = [parse_property(s) for s in properties]

    # Pre-pipeline: SSA -> loop hints -> property slice -> COI -> POR -> symmetry
    ir0 = ssa_and_fold(ir)
    ir1 = bound_loops(ir0)
    ir2, pstats = property_slice(ir1, props)
    ir3, coi_stats = cone_of_influence(ir2, props)
    ir4, por_stats = static_por(ir3)
    ir5, sym_stats = symmetry_reduce(ir4)

    report = {"reductions": {"prop_slice": pstats, "coi": coi_stats, "por": por_stats, "symmetry": sym_stats},
              "backend": None, "result": None}

    # Prefer nuXmv if available
    if _mc_path():
        res = verify_with_smv(ir5, [p.raw for p in props])
        report["backend"] = "SMV"
        if isinstance(res, dict) and "counterexample" in res:
            ce = res["counterexample"]
            ce["line_map"] = map_trace_to_lines(ir, ce.get("trace", []))
        report["result"] = res
        return report

    # Fallback Z3: if invariant and CEGAR requested, run CEGAR
    for p in props:
        if getattr(p, "kind", "") == "invariant" and getattr(p, "expr", None):
            if use_cegar:
                res = cegar_invariant(ir5, p.expr)
                report["backend"] = "z3+cegar"; report["result"] = res; return report
            else:
                res = verify_invariant_z3(ir5, p.expr)
                report["backend"] = "z3"; report["result"] = res; return report

    report["backend"] = "none"
    report["result"] = {"note":"Install nuXmv/NuSMV or express an 'invariant: ...' to use z3 backend."}
    return report
