# src/specs.py  (NEW)
from __future__ import annotations
import re
from typing import List, Dict

# Reusable property builders (tool-neutral text)
def ltl_always(p: str) -> str: return f"LTLSPEC G ({p})"
def ltl_never(p: str) -> str:  return f"LTLSPEC G (!({p}))"
def ltl_response(a: str, b: str) -> str: return f"LTLSPEC G ({a} -> F {b})"
def ltl_bounded_response(a: str, b: str, ms: int) -> str:
    # nuXmv LTL has no metric time; provide UPPAAL query hint alongside.
    return f"// UPPAAL: A[] ({a} imply <> (t <= {ms} and {b}))\nLTLSPEC G ({a} -> F {b})"
def ltl_mutex(a: str, b: str) -> str: return "LTLSPEC G !({} & {})".format(a,b)
def ltl_leads_to(a: str, b: str) -> str: return f"LTLSPEC G ({a} -> F {b})"
def invariant(expr: str) -> str: return f"invariant: {expr}"

# Simple “RAG-lite” matching (can swap with real RAG later)
KEYS = [
    (re.compile(r"\bnever\b.*\bboth\b.*\b(\w+)\b.*\b(\w+)\b", re.I), lambda g: [ltl_mutex(g[0], g[1])]),
    (re.compile(r"\bwhenever\b.*\b(\w+)\b.*\bthen\b.*\b(\w+)\b", re.I), lambda g: [ltl_response(g[0], g[1])]),
    (re.compile(r"\bif\b.*\b(\w+)\b.*\beventually\b.*\b(\w+)\b", re.I), lambda g: [ltl_response(g[0], g[1])]),
    (re.compile(r"\bwithin\s+(\d+)\s*ms\b.*\b(\w+)\b.*\b(\w+)\b", re.I), lambda g: [ltl_bounded_response(g[1], g[2], int(g[0]))]),
    (re.compile(r"\balways\b.*\b(\w+)\b", re.I), lambda g: [ltl_always(g[0])]),
]

def suggest_specs(nl: str, signals: List[str] | None = None) -> List[str]:
    out: List[str] = []
    for rx, fn in KEYS:
        m = rx.search(nl)
        if m:
            out.extend(fn(m.groups()))
    # fallback: no match -> return a safe starter set
    if not out and signals and len(signals) >= 2:
        out.append(ltl_mutex(signals[0], signals[1]))
    return out
