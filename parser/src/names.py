from __future__ import annotations
import re
from typing import Tuple

# Normalize IEC 61131 identifiers with indices/fields into flat names for backends.
# Examples:
#   temp[3]      -> temp__idx_3
#   pump.Q       -> pump__Q
#   arr[i]       -> arr__idx_i     (symbolic index allowed; keep it as identifier)
#   complex.a.b  -> complex__a__b

IDX_RE   = re.compile(r"\[([A-Za-z_][A-Za-z0-9_]*|\d+)\]")
FIELD_RE = re.compile(r"\.([A-Za-z_][A-Za-z0-9_]*)")

def normalize_var(raw: str) -> str:
    s = raw
    # fields first: .field -> __field
    s = FIELD_RE.sub(lambda m: "__" + m.group(1), s)
    # indices: [X] -> __idx_X
    s = IDX_RE.sub(lambda m: "__idx_" + m.group(1), s)
    return s

def denormalize_var(flat: str) -> str:
    # best-effort pretty (for UI later); not used by backends
    s = flat
    s = s.replace("__idx_", "[")  # we'll fix closing later
    # reconstruct fields: __field -> .field
    s = re.sub(r"__([A-Za-z_][A-Za-z0-9_]*)", r".\1", s)
    s = s.replace("[", "[").replace(" ", "")
    # close brackets for indexes we opened
    s = re.sub(r"\[([^\]]+)$", r"[\1]", s)
    return s
