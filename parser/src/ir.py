from dataclasses import dataclass, field
from typing import List, Dict, Optional, Set

@dataclass
class Var:
    name: str
    vtype: Optional[str] = None

    def to_dict(self) -> Dict[str, Any]:
        return {"name": self.name, "type": self.vtype}


@dataclass
class Node:
    id: str
    kind: str                # ASSIGN / IF / WHILE / FOR / CASE / CALL / TIMER / SKIP
    text: str = ""
    reads: Set[str] = field(default_factory=set)
    writes: Set[str] = field(default_factory=set)
    succ: List[str] = field(default_factory=list)   # control-flow successors
    attrs: Dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "id": self.id, "kind": self.kind, "text": self.text,
            "reads": sorted(self.reads), "writes": sorted(self.writes),
            "succ": list(self.succ), "attrs": self.attrs
        }

@dataclass
class ModuleIR:
    name: str = "Main"
    nodes: List[Node] = field(default_factory=list)
    entry: Optional[str] = None
    nodes_by_id: Dict[str, Node] = field(default_factory=dict, repr=False)
    vars: Dict[str, Var] = field(default_factory=dict)
    tasks: List[str] = field(default_factory=list)

    def add(self, node: Node) -> Node:
        self.nodes.append(node)
        self.nodes_by_id[node.id] = node
        if self.entry is None:
            self.entry = node.id
        return node

    def add_edge(self, a: str, b: str) -> None:
        if a in self.nodes_by_id and b in self.nodes_by_id:
            na = self.nodes_by_id[a]
            if b not in na.succ:
                na.succ.append(b)

    def ensure_var(self, name: str, vtype: VType | None = None) -> None:
        if name not in self.vars:
            self.vars[name] = Var(name=name, vtype=vtype or "unknown")
        elif vtype and self.vars[name].vtype == "unknown":
            self.vars[name].vtype = vtype

    def to_dict(self) -> Dict[str, Any]:
        return {
            "name": self.name,
            "entry": self.entry,
            "vars": [v.to_dict() for v in self.vars.values()],
            "nodes": [n.to_dict() for n in self.nodes],
            "tasks": self.tasks
        }

@dataclass
class POU:
    kind: str                # PROGRAM|FUNCTION_BLOCK|FUNCTION
    name: str
    vars: List[Var] = field(default_factory=list)
    nodes: List[Node] = field(default_factory=list)
    entry: Optional[str] = None

@dataclass
class Task:
    name: str
    interval_ms: int
    priority: int|None = None
    program_instance: Optional[str]=None
    program_type: Optional[str]=None

@dataclass
class Config:
    name: str
    resources: Dict[str, List[Task]] = field(default_factory=dict)

@dataclass
class IR:
    config: Optional[Config] = None
    pous: List[POU] = field(default_factory=list)
    globals: List[Var] = field(default_factory=list)
