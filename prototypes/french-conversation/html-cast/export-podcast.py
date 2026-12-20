"""Read the original podcast portraits as SVG, without importing its renderer."""
import ast
import hashlib
import json
import sys
from pathlib import Path


STUDIO = Path(__file__).resolve().parents[3] / "video-editor-service/studio"


def load_definitions(filename, names, namespace):
    source = (STUDIO / filename).read_text()
    selected = []
    for node in ast.parse(source).body:
        if isinstance(node, ast.FunctionDef) and node.name in names:
            node.decorator_list = []
            selected.append(node)
        elif isinstance(node, ast.Assign) and any(
            isinstance(target, ast.Name) and target.id in names for target in node.targets
        ):
            selected.append(node)
    # Only selected, trusted repository definitions; no renderer imports or I/O.
    exec(compile(ast.Module(body=selected, type_ignores=[]), str(STUDIO / filename), "exec"), namespace)


def svg_layer(width, height, drawing, defs="", origin=(0, 0)):
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" '
            f'viewBox="{origin[0]} {origin[1]} {width} {height}" '
            f'stroke-linecap="round" stroke-linejoin="round">'
            f'<defs>{defs}</defs>{drawing}</svg>')


def main():
    namespace = {"layer": svg_layer}
    load_definitions("vector.py", {"gradient"}, namespace)
    load_definitions("hosts.py", {"palette", "portrait", "EMMA_HAIR", "EMMA_FRINGE", "LUCAS_HAIR", "CANS"}, namespace)
    print(json.dumps({
        "portraits": {name: namespace["portrait"](right, headphones="--headphones" in sys.argv)
                      for name, right in (("emma", False), ("lucas", True))},
        "sourceHashes": {name: hashlib.sha256((STUDIO / name).read_bytes()).hexdigest()
                         for name in ("hosts.py", "vector.py")},
    }))


if __name__ == "__main__":
    main()
