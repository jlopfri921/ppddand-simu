import ast
import collections
import json
from pathlib import Path
import re
import sys

ROOT = Path(sys.argv[1] if len(sys.argv)>1 else "backend")
modules = {p.stem: p for p in ROOT.glob("*.py")}
assert modules, "No backend modules"
graph = {}
inventory = []
for name, path in sorted(modules.items()):
    source = path.read_text(encoding="utf-8")
    tree = ast.parse(source, filename=str(path))
    compile(tree, str(path), "exec")
    imports = set()
    functions = []
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            imports.update(alias.name.split(".")[0] for alias in node.names)
        elif isinstance(node, ast.ImportFrom) and node.module:
            imports.add(node.module.split(".")[0])
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            branches = sum(isinstance(n, (ast.If, ast.For, ast.AsyncFor, ast.While, ast.IfExp, ast.ExceptHandler, ast.Match)) for n in ast.walk(node))
            functions.append({"name":node.name,"line":node.lineno,"lines":node.end_lineno-node.lineno+1,"branch_nodes":branches})
    graph[name] = sorted(imports.intersection(modules))
    inventory.append({"module":name,"lines":len(source.splitlines()),"functions":len(functions),"local_imports":graph[name],"largest_functions":sorted(functions,key=lambda f:f["lines"],reverse=True)[:5]})

dockerfile = (ROOT / "Dockerfile").read_text()
copied = set()
for line in dockerfile.splitlines():
    if line.startswith("COPY ") and not line.startswith("COPY --"):
        copied.update(Path(token).stem for token in line.split()[1:-1] if token.endswith(".py"))
assert set(modules) == copied, ("Runtime module packaging mismatch", sorted(set(modules)-copied), sorted(copied-set(modules)))

app_tree = ast.parse(modules["app"].read_text())
router_modules = {n.module for n in app_tree.body if isinstance(n,ast.ImportFrom) and any(a.name=="router" for a in n.names)}
registered = [n for n in ast.walk(app_tree) if isinstance(n,ast.Call) and isinstance(n.func,ast.Attribute) and n.func.attr=="include_router"]
assert len(registered)==len(router_modules), "Router registration count mismatch"
assert router_modules <= set(modules)
# Report cycles conservatively: imports inside functions and conditional
# branches count as edges, so a cycle is a review signal, not proof of failure.
cycles=set()
def visit(node, path):
    for target in graph[node]:
        if target in path:
            cycle=path[path.index(target):]
            rotations=[tuple(cycle[i:]+cycle[:i]) for i in range(len(cycle))]
            cycles.add(min(rotations))
        else:
            visit(target,path+[target])
for module in sorted(graph):
    visit(module,[module])
print(json.dumps({"modules":inventory,"router_modules":sorted(router_modules),"local_import_cycles":[list(c)+[c[0]] for c in sorted(cycles)]},indent=2))
print(f"Backend architecture inventory: {len(modules)} modules, {len(registered)} router registrations")

# Verify direct dependency pins match the transitive constraint inventory.
def dependency_pins(path):
    pins={}
    for raw in path.read_text(encoding="utf-8").splitlines():
        line=raw.split("#",1)[0].strip()
        if not line:
            continue
        match=re.fullmatch(r"([A-Za-z0-9_.-]+)(?:\\[[A-Za-z0-9_,.-]+\\])?==([A-Za-z0-9_.+!-]+)",line)
        assert match, ("Dependency must use an exact version",str(path),line)
        name=re.sub(r"[-_.]+","-",match[1]).lower()
        assert name not in pins, ("Duplicate dependency",str(path),name)
        pins[name]=match[2]
    return pins

direct=dependency_pins(ROOT/"requirements.txt")
locked=dependency_pins(ROOT/"requirements.lock")
assert direct, "No direct dependencies"
assert all(locked.get(name)==version for name,version in direct.items()), "Direct dependency pins differ from constraints"
print(f"Dependency inventory: {len(direct)} direct pins, {len(locked)} constrained packages")
