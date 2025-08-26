# src/replay.py  (NEW)
from __future__ import annotations
from typing import Dict, Any, List, Tuple, Iterable
import os, json, zipfile, tempfile, shutil
from .ir import ModuleIR

def build_waveforms(smv_trace: Dict[str,Any], interesting: Iterable[str] | None = None) -> Dict[str, List[Tuple[int,str]]]:
    """
    Input: parsed smv_trace = {"trace":[{"idx": "...", "vars": {k:v,...}}, ...]}
    Output: { var : [(step, value_str), ...] }
    """
    data: Dict[str, List[Tuple[int,str]]] = {}
    tr = smv_trace.get("trace", [])
    keys = set()
    if interesting:
        keys = set(interesting)
    else:
        # default: include all scalar-looking vars
        for st in tr:
            for k,v in st.get("vars", {}).items():
                if k.startswith("pc") or k.endswith(".pc"): continue
                if "{" in v and "}" in v: continue
                keys.add(k)
    for i, st in enumerate(tr):
        vars_map = st.get("vars", {})
        for k in keys:
            if k in vars_map:
                data.setdefault(k, []).append((i, vars_map[k]))
    return data

def map_trace_to_lines(ir: ModuleIR, smv_trace: Dict[str,Any]) -> List[Dict[str,Any]]:
    """
    Extends line mapping: maps 'pc' variable in each state to IR node & line.
    """
    from .trace_map import map_trace_to_lines as base_map
    return base_map(ir, smv_trace.get("trace", []))

def bundle_artifacts(
    run_name: str,
    out_dir: str,
    smv_model_text: str | None,
    uppaal_xml_text: str | None,
    properties: List[str],
    reductions: Dict[str,Any],
    verify_result: Dict[str,Any],
    ir_snapshot: Dict[str,Any] | None = None,
) -> str:
    """
    Create a reproducible bundle (zip) with models, props, traces, reports.
    Returns the zip file path.
    """
    run_dir = os.path.join(out_dir, run_name)
    os.makedirs(run_dir, exist_ok=True)
    if smv_model_text:
        with open(os.path.join(run_dir, "model.smv"), "w", encoding="utf-8") as f: f.write(smv_model_text)
    if uppaal_xml_text:
        with open(os.path.join(run_dir, "model.xml"), "w", encoding="utf-8") as f: f.write(uppaal_xml_text)
    with open(os.path.join(run_dir, "properties.txt"), "w", encoding="utf-8") as f:
        for p in properties: f.write(p.strip() + "\n")
    with open(os.path.join(run_dir, "reductions.json"), "w", encoding="utf-8") as f:
        json.dump(reductions, f, indent=2)
    with open(os.path.join(run_dir, "result.json"), "w", encoding="utf-8") as f:
        json.dump(verify_result, f, indent=2)
    if ir_snapshot:
        with open(os.path.join(run_dir, "ir.json"), "w", encoding="utf-8") as f:
            json.dump(ir_snapshot, f, indent=2)

    zip_path = os.path.join(out_dir, f"{run_name}.zip")
    with zipfile.ZipFile(zip_path, "w", compression=zipfile.ZIP_DEFLATED) as z:
        for root, _, files in os.walk(run_dir):
            for file in files:
                full = os.path.join(root, file)
                rel = os.path.relpath(full, run_dir)
                z.write(full, arcname=os.path.join(run_name, rel))
    return zip_path
