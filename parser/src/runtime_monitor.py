# src/runtime_monitor.py  (NEW)
from __future__ import annotations
from typing import List

HEADER = """(* Auto-generated safety monitor *)
VAR
    MONITOR_ALARM : BOOL := FALSE;
    MONITOR_LAT  : TIME := T#0ms;
END_VAR

"""

def st_monitor_invariant(name: str, expr: str) -> str:
    """
    Translate an invariant Boolean expr into an ST IF guarding MONITOR_ALARM.
    Example expr: "!(fault & run)"
    """
    body = f"""(* Invariant: {expr} *)
IF NOT ({expr}) THEN
    MONITOR_ALARM := TRUE;
END_IF;
"""
    return HEADER + body

def st_monitor_bounded_response(trigger: str, effect: str, ms: int) -> str:
    """
    Compile bounded response A -> <>_<=ms B using a TON timer.
    """
    fb = f"""VAR
    _br_timer : TON;
END_VAR

(* Bounded response: whenever {trigger}, {effect} must hold within {ms}ms *)
IF {trigger} THEN
    _br_timer(IN := TRUE, PT := T#{ms}ms);
ELSE
    _br_timer(IN := FALSE, PT := T#{ms}ms);
END_IF;

IF _br_timer.Q = TRUE AND NOT ({effect}) THEN
    MONITOR_ALARM := TRUE;    (* deadline missed *)
END_IF;
"""
    return HEADER + fb

def st_monitor_mutex(a: str, b: str) -> str:
    return st_monitor_invariant("mutex", f"!({a} AND {b})")
