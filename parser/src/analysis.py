from __future__ import annotations
from typing import Dict, Any, Set
import re

from .ir import ModuleIR



# deeper static analyses & metrics 

ID_RE = re.compile(r"[A-Za-z_][A-Za-z0-9_]*")

def _collect_ids(text: str) -> Set[str]:
    return set(ID_RE.findall(text or ""))

def cyclomatic_complexity(ir: ModuleIR) -> int:
    E = sum(len(n.succ) for n in ir.nodes)
    N = len(ir.nodes)
    # for one connected component: M = E - N + 2
    return max(1, E - N + 2)

def undefined_variables(ir: ModuleIR) -> Set[str]:
    reads = set().union(*[n.reads for n in ir.nodes]) if ir.nodes else set()
    writes = set().union(*[n.writes for n in ir.nodes]) if ir.nodes else set()
    declared = set(ir.vars.keys())
    # if not typed, consider writes as implicit declarations
    declared |= writes
    return reads - declared

def potential_races(ir: ModuleIR) -> int:
    """Rough heuristic: consecutive writes to same var by independent nodes."""
    races = 0
    last_w = set()
    for n in ir.nodes:
        if n.writes & last_w:
            races += 1
        last_w = n.writes
    return races

def analyze_ir(ir: ModuleIR) -> Dict[str, Any]:
    return {
        "num_nodes": len(ir.nodes),
        "num_vars": len(ir.vars),
        "cyclomatic": cyclomatic_complexity(ir),
        "undefined_vars": sorted(undefined_variables(ir)),
        "potential_races": potential_races(ir),
        "rw_stats": {
            "total_reads": sum(len(n.reads) for n in ir.nodes),
            "total_writes": sum(len(n.writes) for n in ir.nodes),
        }
    }
