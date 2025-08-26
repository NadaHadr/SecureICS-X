# src/cli_verify.py
from __future__ import annotations
import argparse, json, sys, time, os
from antlr4 import InputStream, CommonTokenStream
from build.grammars.StructuredTextLexer import StructuredTextLexer
from build.grammars.StructuredTextParser import StructuredTextParser

from src.st_visitor import IRBuilder
from src.verify import cooperative_verify
from src.to_uppaal import emit_uppaal
from src.to_smv import emit_smv
from src.replay import bundle_artifacts
from src.compliance import evaluate_compliance



 ## purpose: a single command the CI can run to verify ST + props,
 # enforce time limits, fail on violations, and emit a bundle.
def parse_st_file(path: str):
    with open(path, "r", encoding="utf-8") as f:
        code = f.read()
    inp = InputStream(code)
    lex = StructuredTextLexer(inp)
    toks = CommonTokenStream(lex)
    par = StructuredTextParser(toks)
    tree = par.program()
    mod = IRBuilder().visitProgram(tree)
    if not mod.entry and mod.nodes:
        mod.entry = mod.nodes[0].id
    return code, mod

def load_properties(path: str | None) -> list[str]:
    if not path: return []
    with open(path, "r", encoding="utf-8") as f:
        return [line.strip() for line in f if line.strip() and not line.strip().startswith("#")]

def main():
    ap = argparse.ArgumentParser(description="SecurICS-X CLI verifier")
    ap.add_argument("--code", required=True, help="ST source file")
    ap.add_argument("--props", required=False, help="properties file (one per line)")
    ap.add_argument("--out", required=False, help="output json file")
    ap.add_argument("--bundle-dir", default="artifacts", help="where to drop bundle zip (optional)")
    ap.add_argument("--time-budget-sec", type=int, default=600, help="fail if verification exceeds this time (CI guard)")
    ap.add_argument("--require-safe", action="store_true", help="exit nonzero if any property is violated")
    ap.add_argument("--compliance", action="store_true", help="emit compliance report too")
    args = ap.parse_args()

    t0 = time.time()
    code, ir = parse_st_file(args.code)
    props = load_properties(args.props)

    report = cooperative_verify(ir, props)
    dt = time.time() - t0

    # bundle models for reproducibility
    try:
        smv = emit_smv(ir, props)
    except Exception:
        smv = None
    try:
        uppaal = emit_uppaal(ir)
    except Exception:
        uppaal = None

    os.makedirs(args.bundle-dir if hasattr(args, "bundle-dir") else args.bundle_dir, exist_ok=True)
    bundle_path = bundle_artifacts(
        run_name="run",
        out_dir=args.bundle_dir,
        smv_model_text=smv,
        uppaal_xml_text=uppaal,
        properties=props,
        reductions=report.get("reductions", {}),
        verify_result=report,
        ir_snapshot=ir.to_json() if hasattr(ir, "to_json") else None,
    )

    out = {
        "elapsed_sec": dt,
        "report": report,
        "bundle": bundle_path,
    }

    if args.compliance:
        evidence = {
            "properties": props,
            "verified": (report.get("result", {}) or {}).get("returncode", 0) == 0,
            "monitors": 1 if any("invariant" in p.lower() for p in props) else 0,
            "timed_props": sum(1 for p in props if "F " in p or "bounded" in p.lower()),
        }
        out["compliance"] = evaluate_compliance(evidence)

    if args.out:
        with open(args.out, "w", encoding="utf-8") as f:
            json.dump(out, f, indent=2)
    print(json.dumps(out, indent=2))

    # CI guardrails
    if dt > args.time_budget_sec:
        print(f"ERROR: time budget exceeded ({dt:.1f}s > {args.time_budget_sec}s)", file=sys.stderr)
        sys.exit(2)

    if args.require_safe:
        # crude check: if nuXmv stdout mentions counterexample or z3 says violated
        res = report.get("result", {})
        cex = "Counterexample" in (res.get("stdout","") or "") or "counterexample" in res
        violated = (res.get("status","") == "violated")
        if cex or violated:
            print("ERROR: property violated", file=sys.stderr)
            sys.exit(1)

if __name__ == "__main__":
    main()
