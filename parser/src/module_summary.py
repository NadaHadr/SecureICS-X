# src/module_summary.py  (REPLACE)
from __future__ import annotations
import json, os, hashlib
from typing import Dict, List, Optional
from .expr import encode_to_z3

CACHE_DIR = os.path.join(os.path.dirname(os.path.dirname(__file__)), ".cache")
os.makedirs(CACHE_DIR, exist_ok=True)
CACHE_PATH = os.path.join(CACHE_DIR, "contracts.json")

class Contract:
    def __init__(self, name: str, assume: str, guarantee: str, modifies: List[str]):
        self.name = name
        self.assume = assume
        self.guarantee = guarantee
        self.modifies = modifies

    def to_dict(self):
        return {"name": self.name, "assume": self.assume, "guarantee": self.guarantee, "modifies": self.modifies}

    @staticmethod
    def from_dict(d):
        return Contract(d["name"], d["assume"], d["guarantee"], d.get("modifies", []))

# Built-ins (extendable)
DEFAULTS: Dict[str, Contract] = {
    "INTERLOCK": Contract("INTERLOCK", assume="TRUE", guarantee="!(open & close)", modifies=["open","close"]),
    "MUTEX2":    Contract("MUTEX2",    assume="TRUE", guarantee="!(a & b)", modifies=["a","b"]),
    "DEBOUNCE":  Contract("DEBOUNCE",  assume="TRUE", guarantee="!(glitch & out)", modifies=["out"]),
}

def _load_cache() -> Dict[str, Dict]:
    if not os.path.exists(CACHE_PATH): return {}
    try:
        with open(CACHE_PATH, "r", encoding="utf-8") as f:
            return json.load(f)
    except Exception:
        return {}

def _save_cache(data: Dict[str, Dict]) -> None:
    with open(CACHE_PATH, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2)

def _hash_src(src: str) -> str:
    return hashlib.sha256(src.encode("utf-8")).hexdigest()[:16]

def get_contract(fb_name: str, fb_src: Optional[str] = None) -> Optional[Contract]:
    name = fb_name.upper()
    if name in DEFAULTS: return DEFAULTS[name]
    if fb_src:
        key = f"{name}:{_hash_src(fb_src)}"
        cache = _load_cache()
        if key in cache:
            return Contract.from_dict(cache[key]["contract"])
    return None

def put_contract(fb_name: str, fb_src: str, assume: str, guarantee: str, modifies: List[str]) -> Contract:
    c = Contract(fb_name.upper(), assume, guarantee, modifies)
    key = f"{c.name}:{_hash_src(fb_src)}"
    cache = _load_cache()
    cache[key] = {"contract": c.to_dict()}
    _save_cache(cache)
    return c

def z3_apply_contract(name: str, Env, step: int, out_constraints: list, fb_src: Optional[str] = None):
    """
    If contract exists: add Implies(assume(step), guarantee(step+1))
    """
    from z3 import Implies
    c = get_contract(name, fb_src)
    if not c: return
    A = encode_to_z3(c.assume, Env[step])
    G = encode_to_z3(c.guarantee, Env[step+1])
    out_constraints.append(Implies(A, G))
