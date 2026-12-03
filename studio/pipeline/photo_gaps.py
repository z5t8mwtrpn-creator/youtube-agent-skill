"""Check image spacing rule: max scenes in a row without a photo (must be <= 2).
   python3 studio/pipeline/photo_gaps.py productions/<x>/render.py"""
import ast, sys
src = open(sys.argv[1]).read()
tree = ast.parse(src)
lines = photo = None
for node in tree.body:
    if isinstance(node, ast.Assign) and isinstance(node.targets[0], ast.Name):
        if node.targets[0].id == "LINES":
            lines = [e.elts[0].value for e in node.value.elts]
        if node.targets[0].id == "PHOTO":
            photo = set(k.value for k in node.value.keys)
run = best = 0
for sc in lines:
    run = 0 if sc in photo else run + 1
    best = max(best, run)
print("".join("P" if sc in photo else "." for sc in lines), "max gap:", best, "OK" if best <= 2 else "TOO LONG")
sys.exit(0 if best <= 2 else 1)
