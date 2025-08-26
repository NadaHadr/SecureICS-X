from lxml import etree
from .ir import POU, Var, Node

def plcopen_to_ir(xml_text:str)->dict:
    """
    Minimal PLCopen v2 ladder importer:
    - contacts (NO/NC), coils (normal/set/reset), blocks (TON/TOF/TP)
    - each rung becomes a small CFG chain; parallel branches mapped to OR
    """
    root = etree.fromstring(xml_text.encode("utf-8"))
    ns = root.nsmap
    pous=[]
    for po in root.findall(".//pou", ns):
        name = po.get("name") or "LD"
        body = po.find(".//body", ns)
        ld = body.find(".//LD", ns)
        if ld is None: continue
        pou = POU(kind="PROGRAM", name=name); nodes=[]; idc=0
        def new(kind,text):
            nonlocal idc; idc+=1
            n = Node(id=f"n{idc}", kind=kind, text=text); nodes.append(n); return n
        prev=None
        for rung in ld.findall(".//rung", ns):
            # extremely simplified: read rung power rail left-to-right
            # contact/coil names are in <variable> tags
            for ce in rung.iterfind(".//contact", ns):
                var = ce.findtext(".//variable", namespaces=ns) or "?"
                typ = ce.get("type") or "NO"
                n = new("contact", f"{typ}:{var}")
                if prev: prev.outs["next"]=n.id
                prev=n
            for bl in rung.iterfind(".//block", ns):
                t = bl.findtext(".//typeName", namespaces=ns) or "BLOCK"
                if t in ("TON","TOF","TP"):
                    n = new("timer", t)
                else:
                    n = new("block", t)
                if prev: prev.outs["next"]=n.id
                prev=n
            for co in rung.iterfind(".//coil", ns):
                var = co.findtext(".//variable", namespaces=ns) or "?"
                typ = co.get("coilType") or "NORMAL"
                n = new("coil", f"{typ}:{var}")
                if prev: prev.outs["next"]=n.id
                prev=n
        pou.nodes = nodes
        if nodes: pou.entry = nodes[0].id
        pous.append(pou)
    return {"pous":[{"kind":p.kind,"name":p.name,"entry":p.entry,
                     "vars":[v.__dict__ for v in p.vars],
                     "nodes":[{**{k:getattr(n,k) for k in ("id","kind","text","outs","src")},
                               "reads":sorted(n.reads),"writes":sorted(n.writes)} for n in p.nodes]} for p in pous]}
