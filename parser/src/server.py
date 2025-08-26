from fastapi import FastAPI, UploadFile
from pydantic import BaseModel
from antlr4 import *
import tempfile, subprocess, os, shutil, hashlib
from build.grammars.StructuredTextLexer import StructuredTextLexer
from build.grammars.StructuredTextParser import StructuredTextParser
from .st_visitor import IRBuilder
from .plcopen_import import plcopen_to_ir
from fastapi import FastAPI, UploadFile, File, HTTPException, Body
from fastapi.middleware.cors import CORSMiddleware
from typing import List, Optional
import traceback

from .util import build_ir_from_st
from .analysis import analyze_ir
from .verify import cooperative_verify
from .to_smv import emit_smv
from .to_uppaal import emit_uppaal
from .properties import parse_property

from src.specs import suggest_specs

from src.st_visitor import IRBuilder
from src.verify import cooperative_verify
from src.to_uppaal import emit_uppaal
from src.to_smv import emit_smv
from src.to_smv_multitask import emit_smv_multitask, TaskCfg
from src.replay import map_trace_to_lines, build_waveforms, bundle_artifacts
from src.runtime_monitor import st_monitor_invariant, st_monitor_bounded_response, st_monitor_mutex
from src.specs import suggest_specs
from src.compliance import evaluate_compliance



app = FastAPI(title="SecurICS-X Formal Engine", version="0.3")

class ParseResult(BaseModel):
    ok: bool
    diagnostics: str|None=None
    ir: dict|None=None
    ast_hash: str|None=None

def run_matiec(tmpdir, entry):
    p = subprocess.run(["iec2c", entry], cwd=tmpdir, capture_output=True, text=True)
    return p.returncode == 0, p.stdout + p.stderr

def build_ir_from_st(code:str)->dict:
    input_stream = InputStream(code)
    lexer = StructuredTextLexer(input_stream)
    tokens = CommonTokenStream(lexer)
    parser = StructuredTextParser(tokens)
    tree = parser.compilationUnit()
    ir = IRBuilder().visit(tree)
    # dataclass -> dict
    def n2d(n):
        return {**{k:getattr(n,k) for k in ("id","kind","text","outs","src")},
                "reads":sorted(n.reads),"writes":sorted(n.writes)}
    def p2d(p):
        return {"kind":p.kind,"name":p.name,"entry":p.entry,
                "vars":[v.__dict__ for v in p.vars],
                "nodes":[n2d(n) for n in p.nodes]}
    out = {"globals":[v.__dict__ for v in ir.globals],
           "pous":[p2d(p) for p in ir.pous]}
    if ir.config:
        out["config"]={"name":ir.config.name,"resources":{r:[t.__dict__ for t in ts] for r,ts in ir.config.resources.items()}}
    return out

@app.post("/parse-st", response_model=ParseResult)
async def parse_st(file: UploadFile):
    code = (await file.read()).decode("utf-8")
    tmpdir = tempfile.mkdtemp(prefix="iec_")
    try:
        entry = os.path.join(tmpdir, "project.st")
        open(entry,"w",encoding="utf-8").write(code)
        ok, diag = run_matiec(tmpdir, "project.st")
        ir = build_ir_from_st(code) if ok else None
        return ParseResult(ok=ok, diagnostics=diag, ir=ir, ast_hash=hashlib.sha256(code.encode()).hexdigest())
    finally:
        shutil.rmtree(tmpdir, ignore_errors=True)

@app.post("/import-plcopen", response_model=ParseResult)
async def import_plcopen(file: UploadFile):
    xml = (await file.read()).decode("utf-8")
    ir = plcopen_to_ir(xml)
    return ParseResult(ok=True, diagnostics="", ir=ir, ast_hash=hashlib.sha256(xml.encode()).hexdigest())


# --- Optional: Enable CORS for frontend (Blazor, etc.)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],   # tighten in prod
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# ---------- Models ----------
class VerifyReq(BaseModel):
    code: str
    properties: List[str] = []

class ReplayReq(BaseModel):
    code: str
    smv_stdout: str

class MonitorReq(BaseModel):
    kind: str  # "invariant" | "bounded_response" | "mutex"
    expr: Optional[str] = None
    a: Optional[str] = None
    b: Optional[str] = None
    ms: Optional[int] = None

class MultiTaskReq(BaseModel):
    tasks: List[Dict[str,Any]]  # [{name, period_ms, priority, code}, ...]

class ComplianceReq(BaseModel):
    code: str
    properties: List[str] = []
    verified: bool = True
    monitors: int = 1
    timed_props: int = 0

class BundleReq(BaseModel):
    code: str
    properties: List[str] = []

# ---------- Helpers ----------
def parse_st_to_ir(code: str):
    inp = InputStream(code)
    lex = StructuredTextLexer(inp)
    toks = CommonTokenStream(lex)
    par = StructuredTextParser(toks)
    tree = par.program()
    builder = IRBuilder()
    mod = builder.visitProgram(tree)
    # ensure entry
    if not mod.entry and mod.nodes:
        mod.entry = mod.nodes[0].id
    return mod

# ---------- Routes ----------
@app.get("/")
def root():
    return {"ok": True, "service": "SecurICS-X backend", "ts": time.time()}

@app.post("/parse/st")
def parse_st(req: VerifyReq):
    ir = parse_st_to_ir(req.code)
    return {"entry": ir.entry, "nodes": len(ir.nodes), "vars": list(ir.vars.keys())}

@app.post("/verify/st")
def verify_st(req: VerifyReq):
    ir = parse_st_to_ir(req.code)
    report = cooperative_verify(ir, req.properties)
    return report

@app.post("/export/uppaal")
def export_uppaal(req: VerifyReq):
    ir = parse_st_to_ir(req.code)
    xml = emit_uppaal(ir)
    return {"xml": xml}

@app.post("/export/smv")
def export_smv(req: VerifyReq):
    ir = parse_st_to_ir(req.code)
    smv = emit_smv(ir, req.properties)
    return {"smv": smv}

@app.post("/replay/smv")
def replay_smv(req: ReplayReq):
    ir = parse_st_to_ir(req.code)
    # reuse the verify parser for counterexample text
    # parse simple trace blocks from stdout (verify.py uses a parser too; we accept raw)
    # Minimal scrape:
    blocks = []
    current = None
    for line in req.smv_stdout.splitlines():
        if "-> State:" in line:
            if current: blocks.append(current)
            current = {"vars": {}}
        else:
            if current:
                if "=" in line:
                    kv = line.strip().split("=",1)
                    if len(kv)==2:
                        current["vars"][kv[0].strip()] = kv[1].strip()
    if current: blocks.append(current)
    trace = {"trace": blocks}
    line_map = map_trace_to_lines(ir, trace)
    waves = build_waveforms(trace, None)
    return {"line_map": line_map, "waveforms": waves}

@app.post("/runtime/monitor")
def runtime_monitor(req: MonitorReq):
    if req.kind == "invariant" and req.expr:
        return {"st": st_monitor_invariant("inv", req.expr)}
    if req.kind == "bounded_response" and req.a and req.b and req.ms is not None:
        return {"st": st_monitor_bounded_response(req.a, req.b, req.ms)}
    if req.kind == "mutex" and req.a and req.b:
        return {"st": st_monitor_mutex(req.a, req.b)}
    return {"error": "Invalid request; provide fields per kind."}

@app.post("/specs/suggest")
def specs_suggest(nl: str = Body(..., embed=True)):
    return {"specs": suggest_specs(nl)}

@app.post("/export/smv-multitask")
def smv_multitask(req: MultiTaskReq):
    task_list = []
    for t in req.tasks:
        ir = parse_st_to_ir(t["code"])
        cfg = TaskCfg(t["name"], int(t.get("period_ms", 10)), int(t.get("priority", 1)))
        task_list.append((ir, cfg))
    smv = emit_smv_multitask(task_list, props=[])
    return {"smv": smv}

@app.post("/compliance/check")
def compliance_check(req: ComplianceReq):
    evidence = {
        "properties": req.properties,
        "verified": req.verified,
        "monitors": req.monitors,
        "timed_props": req.timed_props,
    }
    rep = evaluate_compliance(evidence)
    return rep

@app.post("/artifacts/bundle")
def artifacts_bundle(req: BundleReq):
    ir = parse_st_to_ir(req.code)
    smv = emit_smv(ir, req.properties)
    xml = emit_uppaal(ir)
    reductions = {"note": "see /verify/st for real stats"}  # you can feed actual stats from a verify call
    result = {"note": "call /verify/st to populate real results"}
    with tempfile.TemporaryDirectory() as tmp:
        zip_path = bundle_artifacts("run", tmp, smv, xml, req.properties, reductions, result, ir_snapshot=ir.to_json() if hasattr(ir, "to_json") else None)
        # copy to a stable path
        final = os.path.join(tmp, "bundle.zip")
        os.rename(zip_path, final)
        with open(final, "rb") as f:
            blob = f.read()
    # return as base64? To keep it simple, return a small manifest and ask client to re-run verify and bundle there.
    return {"note": "Artifacts bundled. For large files, prefer writing to disk on server.", "files": ["model.smv","model.xml","properties.txt","reductions.json","result.json","ir.json (optional)"]}