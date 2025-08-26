from __future__ import annotations
import re
from typing import Any, Dict
from z3 import BoolVal, Bool, IntVal, Int, Not, And, Or, Xor  # type: ignore
from .types import parse_time_literal
from .names import normalize_var

# Normalizer for SMV-ish textual ops
OPS = [
    (r"\bAND\b", "&"), (r"\bOR\b", "|"), (r"\bXOR\b", "^"),
    (r"\bNOT\b", "!"), (r"<>", "!="), (r":=", "="), (r"\bMOD\b", "mod"),
]

def normalize_for_smv(e: str) -> str:
    x = e
    for a,b in OPS: x = re.sub(a, b, x, flags=re.IGNORECASE)
    # normalize composite variables (arr[i], a.b)
    # do a token pass: replace identifiers with normalized forms when they contain [. or .]
    def repl(m):
        tok = m.group(0)
        if '[' in tok or '.' in tok: return normalize_var(tok)
        return tok
    x = re.sub(r"[A-Za-z_][A-Za-z0-9_\.\[\]]*", repl, x)
    return x

TOK = re.compile(r"\s+|[A-Za-z_][A-Za-z0-9_\.\[\]]*|\d+|!=|<=|>=|==|[()!&|^=<>+\-*/]")

def encode_to_z3(e: str, env: Dict[str, Any]) -> Any:
    # normalize variable tokens first
    def repl(m):
        tok = m.group(0)
        if tok[0].isalpha() or tok[0]=='_':
            return normalize_var(tok)
        return tok
    expr = TOK.sub(repl, e)

    tokens = [t for t in re.findall(r"\s+|[A-Za-z_][A-Za-z0-9_]*|\d+|!=|<=|>=|==|[()!&|^=<>+\-*/]", expr) if not t.isspace()]
    i = 0

    def val(tok: str):
        if tok.upper() == "TRUE":  return BoolVal(True)
        if tok.upper() == "FALSE": return BoolVal(False)
        if tok.isdigit():          return IntVal(int(tok))
        ms = parse_time_literal(tok)
        if ms is not None:         return IntVal(ms)
        # variable lookup; prefer bool if declared as such
        return env.get(tok, Int(tok))

    def primary():
        nonlocal i
        tok = tokens[i]
        if tok == '(':
            i += 1; node = disj()
            assert tokens[i] == ')'; i += 1
            return node
        if tok == '!':
            i += 1; return Not(primary())
        node = val(tok); i += 1; return node

    def mul():
        nonlocal i
        node = primary()
        while i < len(tokens) and tokens[i] in ('*','/'):
            op = tokens[i]; i += 1
            rhs = primary()
            node = node * rhs if op == '*' else node / rhs
        return node

    def add():
        nonlocal i
        node = mul()
        while i < len(tokens) and tokens[i] in ('+','-'):
            op = tokens[i]; i += 1
            rhs = mul()
            node = node + rhs if op == '+' else node - rhs
        return node

    def cmp():
        nonlocal i
        node = add()
        if i < len(tokens) and tokens[i] in ('=','==','!=','<','<=','>','>='):
            op = tokens[i]; i += 1
            rhs = add()
            return {"=": node==rhs, "==": node==rhs, "!=": node!=rhs,
                    "<": node<rhs, "<=": node<=rhs, ">": node>rhs, ">=": node>=rhs}[op]
        return node

    def conj():
        nonlocal i
        node = cmp()
        while i < len(tokens) and tokens[i] == '&':
            i += 1; node = And(node, cmp())
        return node

    def xor():
        nonlocal i
        node = conj()
        while i < len(tokens) and tokens[i] == '^':
            i += 1; node = Xor(node, conj())
        return node

    def disj():
        nonlocal i
        node = xor()
        while i < len(tokens) and tokens[i] == '|':
            i += 1; node = Or(node, xor())
        return node

    return disj()
