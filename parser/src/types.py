from __future__ import annotations
import re
from typing import Literal

VType = Literal["bool","int","real","time","unknown"]

TIME_RE = re.compile(r"T#(?P<num>\d+)(?P<unit>ms|s|m)", re.IGNORECASE)

def parse_time_literal(s: str) -> int | None:
    m = TIME_RE.fullmatch(s.strip())
    if not m: return None
    num = int(m.group("num")); unit = m.group("unit").lower()
    return num if unit=="ms" else num*1000 if unit=="s" else num*60000 if unit=="m" else None

def merge_type(a: VType, b: VType) -> VType:
    if a == b: return a
    if "real" in (a,b): return "real"
    if "int"  in (a,b): return "int"
    if "time" in (a,b): return "time"
    if "bool" in (a,b): return "bool"
    return "unknown"
