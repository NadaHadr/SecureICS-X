from __future__ import annotations
import re
from typing import Set, Optional
from antlr4.tree.Tree import ParseTree
from antlr4 import ParserRuleContext

from build.grammars.StructuredTextParser import StructuredTextParser
from build.grammars.StructuredTextVisitor import StructuredTextVisitor

from .ir import ModuleIR, Node, VType

from .types import parse_time_literal
from .names import normalize_var

ID_RE = re.compile(r"[A-Za-z_][A-Za-z0-9_]*")
NUM_RE = re.compile(r"\b\d+\b")
BOOL_LIT_RE = re.compile(r"\b(TRUE|FALSE)\b", re.IGNORECASE)
TIME_LIT_RE = re.compile(r"T#\d+(ms|s|m)", re.IGNORECASE)

def _idents(s: str) -> Set[str]:
    return set(ID_RE.findall(s or ""))

def _has_num(s: str) -> bool:   return bool(NUM_RE.search(s))
def _has_bool(s: str) -> bool:  return bool(BOOL_LIT_RE.search(s))
def _has_time(s: str) -> bool:  return bool(TIME_LIT_RE.search(s))

def _guess_type(expr: str) -> VType:
    if _has_time(expr): return "time"
    if _has_bool(expr): return "bool"
    if _has_num(expr):  return "int"
    return "unknown"

ASSIGN_SPLIT = re.compile(r":=")
IDTOK = re.compile(r"[A-Za-z_][A-Za-z0-9_\.\[\]]*")

def _norm_ids(s: str) -> Set[str]:
    flats = set()
    for m in IDTOK.finditer(s or ""):
        flats.add(normalize_var(m.group(0)))
    return flats

def _parse_fb_call(text: str) -> Dict[str,str]:
    out: Dict[str,str] = {}
    m = re.match(r"\s*([A-Za-z_][A-Za-z0-9_]*)\s*\((.*)\)\s*;?\s*$", text)
    if not m: return out
    out["name"] = m.group(1)
    args = m.group(2)
    depth = 0; buf = ""; parts: List[str] = []
    for ch in args:
        if ch == '(':
            depth += 1; buf += ch
        elif ch == ')':
            depth -= 1; buf += ch
        elif ch == ',' and depth==0:
            parts.append(buf.strip()); buf = ""
        else:
            buf += ch
    if buf.strip(): parts.append(buf.strip())
    for p in parts:
        if ":=" in p:
            k, v = p.split(":=",1); out[k.strip().upper()] = v.strip()
        elif "=>" in p:
            k, v = p.split("=>",1); out[k.strip().upper()] = v.strip()
    return out

class IRBuilder(StructuredTextVisitor):
    """
    Rule-aware builder:
      - IF/ELSIF/ELSE and CASE exact branching
      - WHILE/FOR back-edges
      - ASSIGN read/write sets with normalized ids (arrays/fields)
      - TIMER FBs (TON/TOF) with PT_ms and Q binding
      - line numbers in node.attrs['line']
    """
    def __init__(self):
        super().__init__()
        self.mod = ModuleIR(name="Main")
        self._nid = 0
        self._last_stack: list[Optional[Node]] = [None]

    def _new(self, kind: str, ctx: ParserRuleContext, text: Optional[str]=None,
             reads: Optional[Set[str]]=None, writes: Optional[Set[str]]=None) -> Node:
        self._nid += 1
        t = text if text is not None else ctx.getText()
        n = Node(id=f"n{self._nid}", kind=kind, text=t, reads=reads or set(), writes=writes or set())
        try: n.attrs["line"] = getattr(ctx.start, "line", None)
        except Exception: pass
        self.mod.add(n)
        last = self._last_stack[-1]
        if last: self.mod.add_edge(last.id, n.id)
        self._last_stack[-1] = n
        for v in n.reads | n.writes: self.mod.ensure_var(v, pretty=v)
        if kind in ("IF","WHILE","CASE"):
            for v in n.reads: self.mod.ensure_var(v, vtype="bool")
        return n

    def _push(self): self._last_stack.append(None)
    def _pop(self) -> Optional[Node]: return self._last_stack.pop()

    # ---- Exact rule handlers if present in your grammar ----
    def visitIfStatement(self, ctx):  # type: ignore
        """Handles IF ... THEN {stmts} {ELSIF ... THEN {stmts}} {ELSE {stmts}} END_IF;"""
        t = ctx.getText()
        ifn = self._new("IF", ctx, t, _norm_ids(t), set())
        true_branch_entry = None
        self._push()
        for ch in list(ctx.getChildren()):
            super().visit(ch)
        true_last = self._pop()
        ifn.attrs["true"] = (ifn.succ[0] if ifn.succ else None)

        # synthetic ELSE if no false successor detected
        else_node = Node(id=f"{ifn.id}_else", kind="SKIP", text="ELSE")
        self.mod.add(else_node); self.mod.add_edge(ifn.id, else_node.id)
        ifn.attrs["false"] = else_node.id
        self._last_stack[-1] = else_node
        return None

    def visitCaseStatement(self, ctx):  # type: ignore
        """
        CASE expr OF
           v1: ...;
           v2, v3: ...;
           ELSE ...;
        END_CASE
        """
        t = ctx.getText()
        reads = _norm_ids(t)
        cn = self._new("CASE", ctx, t, reads, set())
        # child order is grammar-specific; we conservatively visit all
        self._push()
        super().visitChildren(ctx)
        self._pop()
        # Add labels list (best-effort string scrape)
        labels = re.findall(r":\s*", t)
        cn.attrs["labels"] = len(labels)
        return None

    def visitWhileStatement(self, ctx):  # type: ignore
        t = ctx.getText()
        wn = self._new("WHILE", ctx, t, _norm_ids(t), set())
        self._push(); super().visitChildren(ctx); body_last = self._pop()
        if body_last: self.mod.add_edge(body_last.id, wn.id)
        return None

    def visitForStatement(self, ctx):  # type: ignore
        t = ctx.getText()
        fn = self._new("FOR", ctx, t, _norm_ids(t), set())
        self._push(); super().visitChildren(ctx); self._pop()
        return None

    # ---- Generic fallback (kept for grammar variants) ----
    def visitChildren(self, node: ParseTree):
        if isinstance(node, ParserRuleContext):
            name = node.__class__.__name__.lower()
            t = node.getText()

            if "assign" in name or ":=" in t:
                if ":=" in t:
                    lhs, rhs = ASSIGN_SPLIT.split(t,1)
                    lhs = normalize_var(lhs.strip())
                    rhs = rhs.strip().rstrip(";")
                    reads = _norm_ids(rhs) - {lhs}
                    self._new("ASSIGN", node, t, reads, {lhs})
                else:
                    self._new("ASSIGN", node, t, _norm_ids(t), set())

            elif name.endswith("ifstatement") or (t.startswith("IF") and "THEN" in t):
                ifn = self._new("IF", node, t, _norm_ids(t), set())
                self._push(); super().visitChildren(node); self._pop()
                if ifn.succ: ifn.attrs["true"] = ifn.succ[0]
                else_node = Node(id=f"{ifn.id}_else", kind="SKIP", text="ELSE")
                self.mod.add(else_node); self.mod.add_edge(ifn.id, else_node.id)
                ifn.attrs["false"] = else_node.id
                self._last_stack[-1] = else_node

            elif "casestatement" in name or t.startswith("CASE"):
                cn = self._new("CASE", node, t, _norm_ids(t), set())
                self._push(); super().visitChildren(node); self._pop()

            elif name.endswith("whilestatement") or t.startswith("WHILE"):
                wn = self._new("WHILE", node, t, _norm_ids(t), set())
                self._push(); super().visitChildren(node); body_last = self._pop()
                if body_last: self.mod.add_edge(body_last.id, wn.id)

            elif name.endswith("forstatement") or t.startswith("FOR"):
                fn = self._new("FOR", node, t, _norm_ids(t), set())
                self._push(); super().visitChildren(node); self._pop()

            elif "ton" in t.lower() or "tof" in t.lower() or "(" in t and ")" in t:
                fb = _parse_fb_call(t)
                if fb.get("name","").upper() in ("TON","TOF"):
                    n = self._new("TIMER", node, t, _norm_ids(t), set())
                    n.attrs["timer"] = fb["name"].upper()
                    pt = fb.get("PT")
                    if pt:
                        ms = parse_time_literal(pt) or 0
                        n.attrs["PT_ms"] = ms
                    out = fb.get("Q")
                    if out:
                        out_flat = normalize_var(out)
                        n.attrs["out"] = out_flat
                        self.mod.ensure_var(out_flat, vtype="bool")
                else:
                    self._new("CALL", node, t, _norm_ids(t), set())

            elif "call" in name or "invoke" in name or "fb" in name:
                self._new("CALL", node, t, _norm_ids(t), set())

        return super().visitChildren(node)