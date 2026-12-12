"""Resolve static absolute and relative imports and reject layer leaks and cycles."""
import ast
from graphlib import CycleError, TopologicalSorter
from importlib.util import resolve_name
from pathlib import Path


def check(root: Path) -> list[str]:
    modules = {}
    for path in root.rglob("*.py"):
        name = ".".join(path.relative_to(root.parent).with_suffix("").parts)
        modules[name.removesuffix(".__init__")] = path
    graph: dict[str, set[str]] = {name: set() for name in modules}
    errors = []
    for name, path in modules.items():
        package = name if path.stem == "__init__" else name.rpartition(".")[0]
        for node in ast.walk(ast.parse(path.read_text(encoding="utf-8"))):
            if isinstance(node, ast.Import):
                targets = [alias.name for alias in node.names]
            elif isinstance(node, ast.ImportFrom):
                try:
                    base = resolve_name("." * node.level + (node.module or ""), package)
                except ImportError:
                    errors.append(f"{name}: invalid relative import")
                    continue
                targets = [base] + [base + "." + alias.name for alias in node.names]
            else:
                continue
            for target in targets:
                if not target.startswith(root.name + "."):
                    continue
                src, dst = name.split("."), target.split(".")
                if len(src) > 1 and src[1] in {"core", "organs", "adapters", "policies"}:
                    if dst[1] not in {"core", src[1]} or (
                            dst[1] == "organs" and src[2:3] != dst[2:3] and len(dst) > 2):
                        errors.append(f"{name}:{node.lineno} forbidden {target}")
                if target in modules and target != package:
                    graph[name].add(target)
    try:
        tuple(TopologicalSorter(graph).static_order())
    except CycleError as exc:
        errors.append(f"cycle: {exc.args[1]}")
    return sorted(set(errors))


def main() -> int:
    errors = check(Path(__file__).resolve().parent)
    print("\n".join(errors) or "Architecture OK")
    return int(bool(errors))
