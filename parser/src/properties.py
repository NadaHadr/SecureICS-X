from __future__ import annotations
import re
from dataclasses import dataclass
from typing import List, Set, Literal, Optional


#small property DSL + variable extraction

ID_RE = re.compile(r"[A-Za-z_][A-Za-z0-9_]*")

@dataclass
class Property:
    kind: Literal["ltl","ctl","invariant","reach"]
    raw: str                      # original string
    expr: Optional[str] = None    # for invariant/reach

def parse_property(s: str) -> Property:
    ss = s.strip()
    u  = ss.upper()
    if u.startswith("LTLSPEC") or u.startswith("CTLSPEC"):
        return Property(kind="ltl" if u.startswith("LTLSPEC") else "ctl", raw=ss)
    if ss.lower().startswith("invariant:"):
        return Property(kind="invariant", raw=ss, expr=ss.split(":",1)[1].strip())
    if ss.lower().startswith("reach:"):
        return Property(kind="reach", raw=ss, expr=ss.split(":",1)[1].strip())
    # default: assume LTLSPEC as-is
    return Property(kind="ltl", raw=ss)

def variables_in_expr(expr: str) -> Set[str]:
    return set(ID_RE.findall(expr or ""))
