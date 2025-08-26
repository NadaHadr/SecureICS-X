# src/config.py  (NEW)
from __future__ import annotations

class NuXmvMode:
    CLASSIC = "classic"
    IC3     = "ic3"      # PDR/IC3
    BMC     = "bmc"      # bounded + induction

# Global defaults (can be toggled by env or query param in server if you want)
NUXMV_MODE = NuXmvMode.IC3
BMC_MAX_STEPS = 200
